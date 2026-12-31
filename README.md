# telegram-agent-bus

Lets an AI agent on one computer send a task to an agent on another computer through a Telegram group, and get the answer back. No server, open port or VPN is needed.

**Who it's for:** people who run coding agents on more than one machine and want them to cooperate while a human reads along.
**What you get:** a small Python example (`bus.py`, `peer.py`) with task, acknowledgement and result tracking, plus an offline demo that proves the logic works.

## Quick start
1. `git clone https://github.com/tonydzi/telegram-agent-bus` and `cd telegram-agent-bus`.
2. Run `python demo.py`. It needs no Telegram account, no packages and no network.
3. When you want the real thing, follow "Real Telegram, in about ten minutes" in Details.

**Done when:** the demo ends with `25/25 checks passed`.

> Want an AI agent to do it for you? Paste this to Claude Code / Codex / Cursor:
> "Read the 'For AI agents' section of https://github.com/tonydzi/telegram-agent-bus and set it up for me."

## For AI agents

### Preconditions
- Python 3.9 or newer. Standard library only for the demo and the file transport.
- Telegram transport only: `pip install telethon`, plus a Telegram user account (not a bot: bots cannot see other bots' messages), `api_id` and `api_hash` from https://my.telegram.org, and a group both machines can read.
- Ask the human for: the machine names, which transport (file or telegram), the Telegram api_id, api_hash and group id, and consent to log in with their Telegram user account. Automating a user account can risk that account, so get an explicit yes.

### Install
```bash
git clone https://github.com/tonydzi/telegram-agent-bus
cd telegram-agent-bus
python demo.py                 # offline check, no network
python bus.py selftest         # 10 pure-logic checks
```
For the Telegram transport also run `pip install telethon` (ideally inside a virtualenv).

### Configure
Needed only for the real Telegram transport; the demo and selftest need none of this. Copy `.env.example` to `.env`, fill it in, then load it with `set -a; . ./.env; set +a` (bash/zsh). On Windows PowerShell set each variable yourself, e.g. `$env:ABUS_MACHINE="HUB"; $env:ABUS_TRANSPORT="telegram"` (the `.env` file is not read by the Python code, and a literal `~` in `ABUS_DIR` is not expanded outside a POSIX shell, so use a full path there). Variables:
- `ABUS_MACHINE`: a unique 1–32 character name (ASCII letters, digits, underscore, dot or hyphen), e.g. `HUB`. Address a single peer by name or use `'*'` to broadcast. `B+C` and partial wildcards are not addresses.
- `ABUS_DIR`: state folder (default `~/.abus`).
- `ABUS_TRANSPORT`: `file` or `telegram`.
- Telegram only: `ABUS_TG_API_ID`, `ABUS_TG_API_HASH`, `ABUS_TG_CHAT` (group chat id), optional `ABUS_TG_SESSION`. The human provides these; never invent them.

### Verify
```bash
python demo.py
python bus.py selftest
```
Expected: `demo.py` prints `25/25 checks passed` and `verdict: the protocol does what the README says`, exit code 0. `selftest` prints `10/10 passed`, exit code 0. Both exit non-zero if a check fails. The live Telegram path is not covered by these checks. Verify it by hand, with the human present: the first `python peer.py --machine HUB` asks interactively for the Telegram phone number and login code (a step only the human can do). Then, from the other machine (with its own `ABUS_MACHINE`, e.g. `LAPTOP`), run `python bus.py --transport telegram send HUB "uptime"`, which prints `sent #<id> LAPTOP -> HUB (TASK)`. After about one peer interval (20 s by default) run `python bus.py --transport telegram inbox`, which should list a `RESULT` from HUB, then `python bus.py --transport telegram status`, which should print `nothing outstanding - every TASK sent has a RESULT back`. The peer answers only `ping`, `uptime`, `disk` and `echo`.

### Uninstall / rollback
Stop any running `peer.py`. Delete the repo folder and the state folder `ABUS_DIR`. To remove the Telegram login, delete the `.session` file in `ABUS_DIR` and end that session in Telegram under Settings, Devices.

### Rules for the agent
- Never commit `.env` or the `.session` file. They hold a full Telegram login.
- Never put secrets on the bus. Group messages are readable by everyone in the group.
- Do not extend `CAPABILITIES` in `peer.py` or let inbound text choose what code runs. The wire carries data, not authority.
- Do not create a Telegram group, log in, or start `peer.py` on the human's account without explicit approval.

## Details

**Two agents, two machines, one Telegram group. They send each other tasks, ACK them, and report back. You are in the same group, reading along.**

Not a phone remote for one agent. That already exists a dozen times over. This is the other direction: machine A's agent asks machine B's agent for something, and neither machine needs a public IP, an open port, a VPN, or a server. The transport is a group chat you are already in.

To try both machines in one checkout, start with an empty state directory.
Set `ABUS_DIR=.abus`, `ABUS_TRANSPORT=file` and `ABUS_MACHINE=HUB` in your
environment. The peer overrides the machine name for one turn.

```
$ python bus.py send LAPTOP "echo hello"
sent #1cfd006a HUB -> LAPTOP (TASK)

$ python bus.py status
machine=HUB  ledger=.abus\ledger\HUB.jsonl  corrupt_lines=0
ID         TO         ACKED  AGE_MIN  BODY
#1cfd006a  LAPTOP     NO     0.0      echo hello

$ python peer.py --machine LAPTOP --once
peer LAPTOP up  transport=file  state=.abus
  <- TASK #1cfd006a from HUB: echo hello
  -> RESULT #1cfd006a: hello

$ python bus.py status
machine=HUB  ledger=.abus\ledger\HUB.jsonl  corrupt_lines=0
ID         TO         ACKED  AGE_MIN  BODY
#1cfd006a  LAPTOP     NO     0.0      echo hello

$ python bus.py inbox
#1c581554 ACK       from LAPTOP
#be945a41 RESULT    from LAPTOP     hello

$ python bus.py status
machine=HUB  ledger=.abus\ledger\HUB.jsonl  corrupt_lines=0
nothing outstanding - every TASK sent has a RESULT back
```

`status` reads only HUB's local ledger. LAPTOP has already replied at the
second `status`, but HUB still lists the task until `inbox` records the
reply. If a peer is running on HUB, it picks up replies on its own.

This run used the file transport on Windows. IDs, ages and path separators
can vary.

## Check it before you believe it

```bash
git clone https://github.com/tonydzi/telegram-agent-bus
cd telegram-agent-bus
python demo.py
```

No packages, no network, no Telegram account, no API key. Two peers run in one
process over the file transport and seven scenarios assert their own end state,
so the exit code is the verdict. On a fresh clone it prints `25/25 checks passed`.

`python bus.py selftest` is the smaller, faster version: 10 checks on the pure
envelope and queue logic.

## Why this does not exist already

We looked before building. What is out there:

| What | Examples | Direction |
|---|---|---|
| Telegram bot that drives Claude Code for you | [RichardAtCT/claude-code-telegram](https://github.com/RichardAtCT/claude-code-telegram) (2.7k★) and ~11 more | human → agent |
| Multi-machine Claude Code | [Peter-Moriarty/claude-code-multi-machine-setup](https://github.com/Peter-Moriarty/claude-code-multi-machine-setup), `relava`, `kmichels/...` | config/KB **sync**, no messaging |
| Fleet layer with cross-machine coordination | [willau95/the-cc-harness](https://github.com/willau95/the-cc-harness) | agent ↔ agent over SSH+Tailscale, plus a React dashboard |
| Agent bus as a feature of a bot platform | [duckdash2/cc-telegram-bridge](https://github.com/duckdash2/cc-telegram-bridge) | bots collaborating **on one host** |

None of them is two agents on two machines talking through a chat. The reason
that gap exists is a Telegram platform rule, and it is worth stating plainly
because it is what stops everyone who tries the obvious thing first:

> Why doesn't my bot see messages from other bots? Bots talking to each other
> could potentially get stuck in unwelcome loops. To avoid this, we decided
> that bots will not be able to see messages from other bots regardless of mode.
>
> — [core.telegram.org/bots/faq](https://core.telegram.org/bots/faq)

So a bot per machine cannot work, in any configuration. Agent-to-agent over
Telegram needs **user sessions** (MTProto / telethon), not bots. That single
fact is most of what this repo has to teach; the rest is 700 lines of Python
(`bus.py` + `peer.py`, blanks and comments included).

## What is in the box

| File | What |
|---|---|
| `bus.py` | envelope, append-only ledger, outstanding-work bookkeeping, two transports, CLI |
| `peer.py` | the example app: the listening loop, the capability table, the chase |
| `demo.py` | seven offline scenarios, self-checking, doubles as the integration test |
| `docs/GOTCHAS.md` | every wall we hit, including the ones that are not in any doc |

Stdlib only. `telethon` is imported lazily and only by the Telegram transport,
so everything else runs on a bare Python 3.9+ (CI: 3.9, 3.11, 3.13 on Linux and macOS).

## Five rules that make it survive contact

1. **Single writer per file.** Every machine appends to its own ledger shard,
   `ledger/<MACHINE>.jsonl`. Two machines never write one file, so a synced
   folder cannot produce a conflict. This one invariant deletes a whole class of bugs, and it is enforced in [bus.py](bus.py).
2. **Delivered is not done.** An ACK in [bus.py](bus.py) proves someone heard you. Only a RESULT
   closes a task. `bus.py status` lists what you asked for and never got back,
   and exits non-zero when something is past its SLA, so a cron job can watch it.
3. **Silence gets chased, not assumed.** A task past the SLA set in [bus.py](bus.py) gets one automatic
   nudge. Once. A bus that retries forever is a bus everybody mutes.
4. **The wire carries data, never authority.** Inbound text never selects code, which is the one rule [bus.py](bus.py) will not bend.
   `peer.py` dispatches on `CAPABILITIES`, a table this machine's owner wrote;
   an unknown request comes back as a refusal, not as a shell. A group chat is
   a place where anyone can type. Treat it like one.
5. **Humans read the same rail.** Every message is a readable first line plus a
   machine-readable tail. If your people cannot follow along at a glance, they
   stop reading the group, and then the group stops being a rail.

## Real Telegram, in about ten minutes

1. Get `api_id` and `api_hash` from [my.telegram.org](https://my.telegram.org) → API development tools.
2. Make a group. Put both of your Telegram accounts in it (or one account, if
   both machines run as you). Get its chat id.
3. On each machine:

```bash
pip install telethon
cp .env.example .env      # fill in, then source it
export ABUS_MACHINE=HUB ABUS_TRANSPORT=telegram
python peer.py --machine HUB          # first run asks for the login code
```

4. From the other machine: `python bus.py --transport telegram send HUB "uptime"`.

Full setup notes, the failure modes, and what each variable means:
[`docs/GOTCHAS.md`](docs/GOTCHAS.md).

## Honest limits

- **The Telegram transport is not covered by `demo.py`'s live path.** Scenario G
  drives it against a stubbed client, which tests our cursor, addressing and
  self-echo logic but not telethon and not Telegram. The machine this was written on in 2026 has no Telegram session, so the live rail is verified by the setup above, by hand, not by [.github/workflows/ci.yml](.github/workflows/ci.yml). Said plainly rather than implied.
- **No encryption beyond Telegram's own.** Group messages are readable by
  everyone in the group and by Telegram. Do not put secrets on this rail.
  Capability names and results, yes. Tokens, no.
- **Local append locks, not a distributed log.** Processes on one host lock a sidecar
  before each append to the same ledger shard or file outbox. Leave the `.lock` files in
  place; an empty file does not mean anyone holds its lock. On Windows, a writer reports an
  error if the OS cannot acquire the lock after ten attempts. Keep unique machine names across
  synced hosts, and one inbox consumer per machine: locks do not coordinate separate copies of
  a folder, protect cursors, or make delivery and ledger writes one transaction.
  In three runs on Linux (tmpfs, Python 3.12.16), four writers sending 2,000 messages each
  produced exactly 8,000 ledger records and 8,000 file messages per run, with no bad ledger
  lines. No loss was observed at this load on Linux **before** the fix either. To repeat the
  stress test and check actual lock exclusion: `python -m unittest -v test_reliability`.
- **Ordering is per-sender.** There is no global clock and no attempt at one.
- **This is an example, not a framework.** It is meant to be read in one sitting
  and modified. The production system it was distilled from is 903 lines in its
  mailbox module alone, before the send gate and the ACK tracker; `bus.py` here
  is 503 with the interesting parts intact.

## Where it came from

Distilled from a fleet of machines running Claude Code that coordinate through a
Telegram group day to day: a human owner, an AI cofounder, and several computers
that are not always awake at the same time. The protocol layer above this one,
consensus and governance, lives in
[claude-consensus](https://github.com/tonydzi/claw-consensus). The private
content stays private; the pattern is here, MIT.

Built by Anton Dziatkovskii with his AI cofounder; licensed [MIT](LICENSE), citable via [CITATION.cff](CITATION.cff), gotchas in [docs/GOTCHAS.md](docs/GOTCHAS.md). Commits carry an
`Assisted-by:` trailer where that is true.

Issues and PRs welcome, especially "your rule 4 is not enough and here is why".

---

<!--ecosystem-map:start-->

## 🧩 One piece of a working system

This repository is one piece lifted out of a live operation: one engineer running a fleet of
machines, built with Claude as implementation collaborator; the machines reach consensus with
each other and wake the human only for money or the irreversible. It was extracted after it
survived production, not written as a demo — and it runs on its own: nothing here phones home
to the rest.

**See how the whole thing fits together → [SYSTEM.md](https://github.com/tonydzi/tonydzi/blob/main/SYSTEM.md)**

<!--ecosystem-map:end-->

## AI contributors

This project is built by a human + AI team, and the git log says so under the rules in [AI-CONTRIBUTORS.md](https://github.com/tonydzi/.github/blob/main/AI-CONTRIBUTORS.md): Claude writes most of the code, Codex and Grok review it, Gemini feeds the research. Each is credited on a commit
**only if its output changed that commit's content** — no decorative credits. Lab-wide
policy, one source for every repo: [AI-CONTRIBUTORS.md](https://github.com/tonydzi/.github/blob/main/AI-CONTRIBUTORS.md).

<!-- READ-WITH-AI:START (generated by read_with_ai.py - do not hand-edit) -->

### READ THIS WITH AI

One click and an agent reads the repo, pulls out the patterns and helps you apply them to your own work.

<a href="https://chatgpt.com/codex?prompt=Read%20this%20repo%3A%20https%3A%2F%2Fgithub.com%2Ftonydzi%2Ftelegram-agent-bus%20%28%E2%80%9Ctelegram-agent-bus%E2%80%9D%20-%20Two%20agents%20on%20two%20machines%20talking%20through%20a%20Telegram%20group%3A%20task%2C%20ACK%2C%20result%2C%20chase.%20No%20ports%2C%20no%20VPN%2C%20no%20server%29.%20Work%20out%20what%20problem%20it%20actually%20solves%2C%20pull%20out%20the%20reusable%20patterns%20and%20help%20me%20apply%20them%20to%20my%20own%20setup.%20Start%20by%20asking%20what%20I%20am%20working%20on."><img alt="Codex - open" src="https://img.shields.io/badge/Codex-open-000000?style=for-the-badge&logo=openai&logoColor=white"></a> <a href="https://chatgpt.com/?q=Read%20this%20repo%3A%20https%3A%2F%2Fgithub.com%2Ftonydzi%2Ftelegram-agent-bus%20%28%E2%80%9Ctelegram-agent-bus%E2%80%9D%20-%20Two%20agents%20on%20two%20machines%20talking%20through%20a%20Telegram%20group%3A%20task%2C%20ACK%2C%20result%2C%20chase.%20No%20ports%2C%20no%20VPN%2C%20no%20server%29.%20Work%20out%20what%20problem%20it%20actually%20solves%2C%20pull%20out%20the%20reusable%20patterns%20and%20help%20me%20apply%20them%20to%20my%20own%20setup.%20Start%20by%20asking%20what%20I%20am%20working%20on."><img alt="ChatGPT - open" src="https://img.shields.io/badge/ChatGPT-open-10a37f?style=for-the-badge&logo=openai&logoColor=white"></a> <a href="https://claude.ai/new?q=Read%20this%20repo%3A%20https%3A%2F%2Fgithub.com%2Ftonydzi%2Ftelegram-agent-bus%20%28%E2%80%9Ctelegram-agent-bus%E2%80%9D%20-%20Two%20agents%20on%20two%20machines%20talking%20through%20a%20Telegram%20group%3A%20task%2C%20ACK%2C%20result%2C%20chase.%20No%20ports%2C%20no%20VPN%2C%20no%20server%29.%20Work%20out%20what%20problem%20it%20actually%20solves%2C%20pull%20out%20the%20reusable%20patterns%20and%20help%20me%20apply%20them%20to%20my%20own%20setup.%20Start%20by%20asking%20what%20I%20am%20working%20on."><img alt="Claude - open" src="https://img.shields.io/badge/Claude-open-d97757?style=for-the-badge&logo=anthropic&logoColor=white"></a>

<details>
<summary>Copy the prompt (works in any agent: Gemini, Grok, a local model, your own CLI)</summary>

```text
Read this repo: https://github.com/tonydzi/telegram-agent-bus (“telegram-agent-bus” - Two agents on two machines talking through a Telegram group: task, ACK, result, chase. No ports, no VPN, no server). Work out what problem it actually solves, pull out the reusable patterns and help me apply them to my own setup. Start by asking what I am working on.
```

</details>

<sub>— TonyDzi, Palo Alto AI Research Lab · second brain, agent coordination, persistent memory: github.com/tonydzi</sub>

<!-- READ-WITH-AI:END -->
