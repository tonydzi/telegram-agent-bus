"""Offline regression tests for shared local writers and addressed delivery."""
import builtins
import multiprocessing
import os
import platform
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bus


def _send_many(root, worker, count, ready):
    sender = bus.Bus(machine="A", root=root, transport="file")
    ready.wait(timeout=30)
    for i in range(count):
        sender.send("B", "%d:%d %s" % (worker, i, "y" * 300))


class ReliabilityTests(unittest.TestCase):
    def test_concurrent_senders(self):
        workers, per_worker = 4, 2000
        ctx = multiprocessing.get_context("spawn")
        gate = ctx.Barrier(workers)
        with tempfile.TemporaryDirectory() as root:
            procs = [ctx.Process(target=_send_many, args=(root, i, per_worker, gate))
                     for i in range(workers)]
            try:
                for proc in procs:
                    proc.start()
                for proc in procs:
                    proc.join(timeout=60)
                    self.assertEqual(proc.exitcode, 0, "writer failed or timed out")
            finally:
                for proc in procs:
                    if proc.is_alive():
                        proc.terminate()
                    if proc.pid is not None:
                        proc.join()
            records = list(bus.Ledger(root, "A").read())
            good = [r["env"]["body"] for r, ok in records if ok]
            # Read the transport directly: the application has a separate replay filter.
            wire = [e["body"] for e in bus.FileTransport(root, "B").fetch()]
            print("%s %s: %d writers x %d; ledger %d valid / %d corrupt; outbox %d" %
                  (platform.system(), platform.python_version(), workers, per_worker,
                   len(good), len(records) - len(good), len(wire)), flush=True)
            expected = ["%d:%d %s" % (i, j, "y" * 300)
                        for i in range(workers) for j in range(per_worker)]
            self.assertEqual(len(records), len(good))
            self.assertCountEqual(good, expected)
            self.assertCountEqual(wire, expected)

    def test_data_file_opened_under_writer_lock(self):
        # Probe from another process at the point where each data file is opened.
        # An 8,000-record stress run alone can pass even with no lock on Linux.
        probe = """
import errno, os, sys
with open(sys.argv[1], 'a+b') as lock:
    try:
        if os.name == 'nt':
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        if exc.errno in (errno.EACCES, errno.EAGAIN):
            sys.exit(42)
        raise
"""
        attempts = []

        def checked_open(path, mode, *args, **kwargs):
            if mode == "a" and str(path).endswith((".jsonl", ".outbox")):
                result = subprocess.run([sys.executable, "-c", probe, str(path) + ".lock"],
                                        capture_output=True, text=True, timeout=10)
                attempts.append((Path(path).name, result.returncode))
            return builtins.open(path, mode, *args, **kwargs)

        with tempfile.TemporaryDirectory() as root:
            sender = bus.Bus(machine="A", root=root, transport="file")
            with patch.object(bus, "open", checked_open, create=True):
                sender.send("B", "one")
        self.assertEqual(attempts, [("A.outbox", 42), ("A.jsonl", 42)])

    def test_recipient_sets_and_invalid_send(self):
        with tempfile.TemporaryDirectory() as root:
            def cli(*args):
                return subprocess.run(
                    [sys.executable, str(Path(__file__).with_name("bus.py")),
                     "--transport", "file", "--machine", "A", "send", *args],
                    env=dict(os.environ, ABUS_DIR=root), capture_output=True, text=True,
                    timeout=10)

            for to, body in (("B", "direct"), ("*", "broadcast")):
                self.assertEqual(cli(to, body).returncode, 0)
            for name, bodies in (("A", []), ("B", ["direct", "broadcast"]),
                                 ("C", ["broadcast"])):
                receiver = bus.Bus(machine=name, root=root, transport="file")
                self.assertEqual([e["body"] for e in receiver.fetch()], bodies)
            for invalid in ("B+C", "B*", "B\n", "", "x" * 33):
                with self.subTest(invalid=invalid):
                    result = cli(invalid, "bad address")
                    self.assertNotEqual(result.returncode, 0, result.stdout)
                    self.assertIn("address", result.stderr.lower())
                    self.assertNotIn("sent #", result.stdout)
            self.assertEqual(len(bus.Ledger(root, "A").records()), 2)
            self.assertEqual(len((Path(root) / "wire/A.outbox").read_bytes().splitlines()), 2)

    def test_wire_uses_same_address_grammar(self):
        env = bus.envelope("A", "B", "TASK", "example")
        for field, value in (("frm", "*"), ("frm", "A\n"), ("to", "B+C"),
                             ("to", "B*"), ("to", "B\n")):
            with self.subTest(field=field, value=value):
                self.assertIsNone(bus.from_wire(bus.to_wire(dict(env, **{field: value}))))
                with self.assertRaises(ValueError):
                    bus.envelope(value if field == "frm" else "A",
                                 value if field == "to" else "B", "TASK", "example")


if __name__ == "__main__":
    unittest.main()
