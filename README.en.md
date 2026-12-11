# Mando (local network)

🇬🇧 English · [🇪🇸 Español](README.md)

Mando is a remote control for your coding agent: drive Claude Code from your phone's browser, **only within your local network**. Control doesn't go through Telegram, Slack or any other external service.

> **It used to be called "Claude Remoto".** If you're coming from that version, your data (token, devices, 2FA, rules, history, audit log and usage) migrates by itself to the new `~/.mando*` files when you update. If you used autostart, run `python server.py --install-autostart` again: it replaces the old one. If your `.env` sets `STATE_FILE`, `HISTORY_FILE`, `AUDIT_FILE` or `USAGE_FILE` with the old name (the example came that way), they're migrated too; the server tells you so you can change or delete those lines.

> **Independent, unofficial project**, not affiliated with or endorsed by Anthropic. "Claude" and "Claude Code" are trademarks of Anthropic. For the official remote control feature, see the Claude Code documentation.

## Who is it for?
For people who use **Claude Code with the API**, and especially **through a corporate AI gateway**: the case where the company provides access to Claude through its own proxy or gateway (`ANTHROPIC_BASE_URL`), with its own authentication and controls.

In those cases Claude Code's [official Remote Control](https://code.claude.com/docs/en/remote-control) isn't available. According to its documentation, it requires signing in with a claude.ai subscription (Pro, Max, Team or Enterprise): it doesn't support API keys, and it doesn't work when `ANTHROPIC_BASE_URL` points to a gateway or proxy, nor with Amazon Bedrock, Google Cloud or Microsoft Foundry.

Mando fills that gap:
- **It works with your current setup:** the API key or the company gateway, with its proxy and certificates, and the MCP servers you use.
- **What you do from your phone doesn't go through any external service:** it travels over your local network, or over your VPN when you're away.

If you have a compatible subscription and don't use a gateway, the official Remote Control may be simpler for you.

> ⚠️ **Security notice.** Anyone who has the access token can run commands on your computer through Claude Code.
> - Use it only on networks you trust.
> - Don't share the token or the QR code.
> - To access it from outside your home, use the [VPN](docs/vpn-tailscale.md): the server doesn't accept connections from the internet.
> - On corporate computers, check with your IT department first.
>
> More details in [SECURITY.md](SECURITY.md).

```
Phone (browser) ──local Wi-Fi──▶ your PC :8765 ──▶ Claude Code ──▶ Claude API (or your company's gateway) / MCP servers
```

Claude Code still needs internet access to talk to the Claude API (or to your company's AI gateway, if you use one) and to the MCP servers you have configured. What stays **only on the local network** is the connection between your phone and your PC.

## Language
The interface is available in **Spanish and English**. By default it follows the browser's language (Spanish if the browser is in Spanish, English otherwise), and you can change it on each device in ☰ → 🌐 Language. The language also applies to the login page, to alerts with the app closed and to voice dictation with Whisper. The console (installer, guided setup, QR banner, autostart and `server.py` options) follows the system language; set it with `MANDO_LANG=es` or `en` in `.env` (the guided setup writes it down). The guides in `docs/` and the server's detailed log are in Spanish.

## What's included
- Chat with Claude Code and Markdown, with **real-time replies**: text appears while Claude writes it, with a blinking cursor, and looks the same on every device even if you connect halfway through the reply. Turn it off with `STREAM_TEXT=0`.
- Decision cards with buttons: ✅ Approve / ❌ Reject / ♾️ Always. Claude's questions show one button per option, with multiple selection when appropriate.
- **Pattern-based approval rules** (☰ → ⚖️ Rules, or "⚖️ Create a rule for cases like this" on a card):
  - **⛔ Always block:** applies in any mode, even in "Accept edits", through a hook that runs before each tool. Claude receives the reason. It comes with default rules you can delete: `rm -rf`, `git push --force`, `curl … | sh`, `sudo` and editing `.env`.
  - **✅ Always approve:** skips the card for what you always approve, for example `git status*`, `npm test*` or `mcp__myserver__get*` (an MCP server's reads). For safety, it never applies to chained commands (`&&`, `;`, `|`, `$(…)`, redirections): `npm test && rm -rf x` asks again.
  - Types: command, file editing, file reading, MCP tool and web. Patterns use `*` as a wildcard and paths are compared absolute or relative to the folder. Every approval or block by rule is noted in the chat.
- **Permission mode from the interface:** the button next to the folder (🛡️ *Ask*) opens the selector:
  - 🛡️ **Ask:** asks for approval for everything that isn't pre-approved (default).
  - ✏️ **Accept edits:** approves file edits only; commands, Jira and everything else still ask.
  - 📋 **Plan only:** Claude investigates and proposes a plan without touching anything. The plan arrives in a formatted card with three options: **Approve plan**, **Approve and accept edits** or **request changes** with a comment.

  The change applies immediately, even with a task running, is seen on all devices and is kept across restarts. The initial mode is set with `PERMISSION_MODE`. For safety, the mode that skips all permissions isn't offered.
- **Message queue:** while Claude works you can keep sending. Each message appears as "⏳ queued" on all your devices and runs only when the current task ends, in order, as a normal task with its decisions.
  - ✕ removes a message from the queue. ⏹ stops the task and empties the queue.
- **Stop** (⏹ next to send, or Esc with the text box empty): appears only while Claude works. That task's pending decisions are cancelled on all devices, and if Claude manages to ask for something right as it stops, it no longer shows up as a card.
  - Each tab has its own queue, of up to 10 messages. Direct templates can also be queued.
  - If the server restarts, queued messages are marked as not sent.
- **Choose the model** (🧠 next to the mode): each tab can use a different model, for example a faster one for simple tasks.
  - The change applies immediately, also with a task running, and is kept across restarts.
  - "Default" is whatever you have configured in Claude Code.
  - The list is set with `CLAUDE_MODELS`. With a gateway, use the exact names it accepts, for example `default,claude-sonnet-5,claude-opus-5`.
- **Theme** (☰ → 🌓 Theme): automatic (follows the system), light or dark. Saved on each device.
- **Language** (☰ → 🌐 Language): automatic (browser language), Spanish or English. Saved on each device.
- **Help and guide** (☰ → ❓): explains each feature by section, with a search box. The first time, the empty chat offers "See the quick guide".
- **Keyboard shortcuts** on desktop: Alt+1…6 switches tabs, Alt+T creates one, Ctrl/⌘+K opens the menu, "/" goes to the box, A and R approve or reject the first pending card (Alt+A and Alt+R also while typing), and "?" shows all shortcuts.
- **Compact chat** (☰ → 🧹): Claude's consecutive actions ("Read…", "Grep…") are grouped into a "🔧 N actions" line that expands when tapped. Remembered on each device.
- **Tasks in this tab** (☰ → 📋): lists the tasks, newest first, with their result, duration, cost and files changed. Tapping one takes the chat to that part.
- **Repeat or edit the last message:** under your last message there's "✏️ Edit" (copies it to the box) and "↻ Repeat". With the box empty, ↑ brings it back too.
- **Retry a failed task:** the "⚠️ Finished with an error" line has "↻ Retry", which sends the same task again (without the screenshots).
- **Context usage:** the tab bar shows how much of the context window the conversation uses (📚, amber from 70 % and red from 85 %). Past 80 % it warns once, and tapping it offers to compact (`/compact`) or start a new conversation.
- **Mention files with @:** typing "@" in the box shows the list of files in the tab's folder (git's files, without the ignored ones; or the folder, without `node_modules` and the like). It filters as you type, even with skipped letters ("srcap" finds `src/app.py`).
- **Commit from the summary of changes:** in a git repository, "✔️ Commit" commits only that task's files (anything else you have uncommitted is left alone), with a proposed message you can edit. Optionally it pushes them and opens a pull request with `gh`, on a new branch if you're on the main one. It uses your git configuration and credentials; if something is missing, it shows git's error.
- **Undo a task's changes:** the summary of changes has "↩️ Undo these changes", which puts the files back as they were before the task (created ones are deleted and deleted ones come back). It doesn't touch files changed afterwards, nor those outside the allowed folders. It can be done once per task, while the server stays on.
- **Full-screen diff:** the ⤢ button on each diff opens it large, complete, with adjustable text size and the option to wrap long lines.
- **No connection to the PC:** if it drops for more than a few seconds, a bar tells you how long it's been and offers a button to retry; when it comes back it shows "Connected again".
- **Approve everything in a task:** when Claude asks for many approvals in a row, "⏩ Approve everything in this task" on the card approves that one, the tab's pending ones and whatever it asks for until the task ends. Block rules still apply, it's recorded in the audit log, and "⏩ Approving everything" shows at the bottom so you can go back to being asked.
- **Cards that close by themselves:** they say why (you stopped the task, Claude withdrew the request because the task took another path, or it was already answered on another device).
- **Cost and usage** (☰ → 💲 Usage): totals for today, 7 and 30 days, a per-day chart and the breakdown by tab and by model. Each task shows its cost and tokens when it finishes.
  - Stored in `~/.mando-usage.jsonl`, readable only by your user and **without the text of the tasks**.
  - The tab bar shows what the open conversation has spent (💲, or tokens with Codex); tapping it opens usage. There you can also ask for a warning when a single task costs more than an amount.
  - The cost is Claude Code's estimate based on public prices. With a corporate gateway the actual charge may differ, which is why tokens are shown too.
  - If your company has different contracted prices, Claude Code applies them to its estimates with the `modelPricing` setting in its configuration (for example `"modelPricing": {"multiplier": 0.6}` in `~/.claude/settings.json`), and Mando shows the adjusted figure.
- **New version notice:** at startup and once a day, the server checks the latest version published on GitHub. If there's a newer one, the page shows a bar with "See what's new", which can be dismissed.
  - It's an anonymous query to GitHub that doesn't send any of your data. It uses your proxy and CA if configured.
  - Turn it off with `UPDATE_CHECK=0`.
  - The installed version is shown in ☰ → Status and with `python server.py --version`.
- **Configuration backup** (☰ → 💾 Backup): downloads a file with your rules, templates, Jira configuration and tabs, and optionally the device's preferences. Use it to move to another PC or keep a copy.
  - **No secrets included:** not the token, the device sessions, 2FA, the audit log or the history.
  - When importing you choose which sections to bring and whether to add them to what you have or replace it. Everything is validated just as if you created it by hand.
  - Tabs are only added, and folders that don't exist on that PC are skipped with a notice.
- **Search the conversation** (🔍 or Ctrl+F / ⌘+F): searches the open tab's history, ignoring case and accents. It highlights each match and shows how many there are. With ▲ ▼, or Enter and Shift+Enter, you jump between them, starting with the most recent. The search runs in your browser: nothing is sent to the server.
  - With several tabs, 🗂️ searches **all of them**: each tab shows how many matches it has, the counter indicates which one the current match is in and, when you jump to a match in another tab, that tab opens. The chosen mode is remembered on the device.
- **Export to Markdown** (☰ → 📝): downloads or copies the open tab's conversation as an `.md`, for example to paste it into a ticket or the documentation.
  - It includes your messages, Claude's replies with their formatting, and each task's summary (duration, cost and tokens).
  - Optionally it includes the tools used and the decisions with what you answered.
  - Screenshots aren't included, only how many there were.
  - The audit log records that it was exported, but not the content.
- **Monthly spending limit** (☰ → 💲 Usage): you set an amount in US$ per month and the % at which you want a warning (80 % by default).
  - As you get close, a bar appears at the top, on all your devices.
  - Reaching the limit **doesn't cut off the running task**: new tasks just stop starting, including queued ones. You can raise the limit or choose "Continue this month"; the next month it applies again.
  - It counts from the 1st of the month with Claude Code's estimated cost. With a corporate gateway the actual charge may differ.
  - The initial value is set with `SPEND_LIMIT_USD` (0 = no limit) and `SPEND_WARN_PCT`. It's included in the backup, and the audit log records the changes and blocked tasks.
- **Summary of changes** when each task ends: a 📝 card with the files Claude changed (new, modified and deleted) and how many lines changed. Tapping a file shows its diff, in the same format as the edit cards. That way you review from your phone before committing.
  - In a git repository everything that changed during the task shows up, including what was done with commands (a formatter, `sed`, `npm install`…). Changes you already had before the task aren't shown. The repository is only read, never modified.
  - Outside git, the files edited with Claude's editing tools show up.
  - Binary or very large files show up without a diff. Turn it off with `CHANGES_SUMMARY=0`.
- **Suggested rules:** if you approve the same command twice (for example `npm test`) or the same MCP tool, "⚖️ Always allow?" appears with the exact pattern. One tap creates the rule, and next time it's approved automatically.
  - Nothing risky is ever suggested: deleting, moving, installing, publishing, `push` or `reset`, `sudo`, `curl`, running code with `-c`, or commands with `&&`, `;` or `|`. Nor file edits.
  - "Not now" offers it again after two more approvals; "Don't suggest again" dismisses it for good.
  - Configured with `RULE_SUGGEST_AFTER` (approvals before suggesting; 0 = off).
- **Attach text files** (📎): besides screenshots, you can attach logs, code or configuration (`.log`, `.txt`, `.json`, `.yaml`, `.py`…) for Claude to analyze. Up to 5 files per task, 200 KB each.
  - The content goes **only to Claude**: the chat, the history and the audit log keep only the name and size.
  - Secrets files (`.env`, `.pem`, `.key`, SSH keys, `credentials.json`…) are never attached, even if you pick them by mistake.
- **Scheduled tasks** (☰ → ⏰ Scheduled): they send an instruction to a tab at the time you choose, for example "run the tests and summarize the failing ones" Monday to Friday at 8:00, or once on a date. You can start from a template.
  - They behave as if you had typed them: if Claude is working, they go to the queue, and they respect the spending limit. **Each permission still asks for your approval**: if nobody answers, it's rejected.
  - They use the PC's clock. If the computer was off or asleep at that time, they don't run later; you're told in the chat.
  - From the list you can run one now (▶️), pause it, edit it or delete it. Up to 20; the audit log records each change and each run.
- **Daily summary** (☰ → 📊 Today's summary): tasks done and with errors, approved and rejected decisions, files changed, cost, tokens and time, in total and per tab.
  - If you turn it on, it arrives by itself in the chat at the time you choose (PC time), on days with activity. If you have Web Push, a generic alert arrives too. The initial value can be set with `DAILY_SUMMARY_AT=18:00`.
  - It doesn't include the text of tasks or replies.
- **Diff on edit cards:** before approving an `Edit`, `MultiEdit` or `Write` you see the change like on GitHub: removed lines in red, added in green, with real line numbers and context, read from the file on your PC. Long changes appear folded with "Show all". If the file can't be read (for example, because it's binary or very large), the before and after are shown anyway, without line numbers.
- **Reject with a comment:** with "💬 Reject with a comment" you tell Claude what to do differently (for example, "use `make test` instead of `pytest`"). Claude receives the reason and proposes another way forward, instead of stopping. In questions, "✏️ Other answer" lets you write a free answer instead of picking an option. All your devices see the comment on the card.
- **Parallel sessions** (tabs under the top bar): for example one per project or per ticket, so Claude works on one while you review another.
  - If a tab you're not looking at is waiting for a decision, it turns amber with a soft pulse and shows how many it has pending. The bar "◆ "Front" is waiting for your decision → Go" also appears, taking you to the card. The tab bar scrolls by itself so that tab is visible.
  - Each session has its own Claude Code, folder, permission mode, history and decisions. ⏹ and the mode affect only the open tab. When the maximum is reached (`MAX_SESSIONS`, 6 by default), ＋ is dimmed and tapping it explains how to free one.
  - Tabs show ◆ when waiting for a decision, a pulsing dot while working and • when there's news you haven't seen.
  - **＋** creates a session (name and folder). Tapping the open tab lets you rename or close it; closing it stops its task and deletes its history.
  - Each device remembers its open tab: you can see one on the PC and another on the phone.
  - Notifications carry the session name, and tapping them opens that tab. Reading aloud only reads the open tab and announces the others' decisions.
  - Up to 6 sessions (`MAX_SESSIONS`). Each keeps a Claude Code process running. Rules, templates, Jira and security are shared by all.
- Menu with: new conversation, resume an earlier conversation (including terminal ones), change folder, status and stop. Everything applies to the open tab.
- If you close the browser or the Wi-Fi drops, when you come back you see the history and pending decisions.
- **Persistent history:** the chat is stored on your PC (`~/.mando-history.json`, last 400 events) and restored when the server restarts. Decisions left unanswered appear as "⚠️ Expired", because Claude no longer waits for them. Delete it from ☰ → 🔐 Security, or turn it off with `HISTORY_PERSIST=0`.
- **Several devices in sync:** you can have the same session open on the PC and on the phone. What you do on one, including approving or answering, appears instantly on the other, without refreshing:
  - A heartbeat every 10 s detects silently dropped connections (locked screen, Wi-Fi change) and reconnects by itself.
  - When you return to the tab or the network comes back, the page resyncs.
  - If a proxy or antivirus holds back the live connection, the page switches by itself to *polling* mode (long-polling).
  - Each event has a number, so nothing is duplicated or lost when reconnecting.
  - The dot in the top bar shows the state: 🟢 connected, 🟠 working, 🔴 reconnecting. Tapping it shows whether it's real time or polling.
- **Work indicator** while Claude works: an animated symbol (✢ ✳ ✶ ✻ ✽), a shimmering verb that rotates every 3 s, the elapsed time and the tool in use. When it's waiting for a decision it changes to "◆ Waiting for your decision…"; tapping it takes you to the card. It looks the same on all devices and respects the system's *reduce motion* option.
- **Decision alerts:** when Claude asks you to approve, reject or answer:
  - an alert sounds, repeats every 30 s while it's pending and the phone vibrates;
  - a **system notification** appears with **Approve / Reject** buttons, to decide without opening the app; questions open the card directly;
  - when you decide on any device, the notification disappears from all of them;
  - the screen stays on while Claude works, so the phone doesn't freeze the page.
- **Voice instructions** (🎤 next to Send): you dictate the task and the text appears in the box so you can review it before sending. With Whisper the voice is transcribed **on your PC**, without leaving your network. See [Voice](#voice-instructions).
- **Attach screenshots** (📎 next to the box): up to 5 images per task, for example an on-screen error or a design.
  - On the phone you choose camera, photos or files. On the PC you can also paste a screenshot (Ctrl+V) or drag it.
  - The browser shrinks them to a maximum of 2000 px before sending.
  - They go straight to Claude, without being stored on your PC or in the project. The chat keeps only a thumbnail, visible on all your devices.
  - You can send just the image, without text.
- **"/" commands with autocomplete:** typing `/` shows the list of commands your Claude Code offers, with description and arguments: the built-in ones (like `/compact` or `/context`), your project's in `.claude/commands`, skills and your MCP servers' prompts. It filters as you type. On the PC you pick with ↑/↓ and Enter or Tab, and on the phone by tapping. The list is requested from Claude Code the first time and again when the folder changes. Some interactive terminal commands may not work outside it.
- **Jira links** (☰ → 🎫 Jira): ticket keys in the chat, like `ABC-123`, become links that open the ticket in a new tab.
  - You set the address once (`https://yourcompany.atlassian.net`, or `JIRA_URL` in `.env`) and it applies on all your devices.
  - To avoid false positives, `UTF-8`, `SHA-256`, `ISO-8601` and the like are ignored. You can limit links to your projects (`ABC, DEV` or `JIRA_PROJECTS`).
  - Nothing is linked inside code blocks, and the link doesn't send your local server's address to Jira.
- **Templates** (⚡): buttons above the text box with frequent instructions, the same on all your devices.
  - The ones marked with ➤ are sent when tapped, for example "Run tests" or "Git status".
  - The ones with fields, like `Review ticket {ticket}…`, ask you for them when tapped (each field once, even if it repeats) and show how it will look. With `{field:value}` the field comes with that default value, for example `Deploy {service} to {environment:staging}`. If they're also marked to send directly, they're sent when you finish the fields.
  - They're created, edited, ordered and deleted in ☰ → ⚡ Templates. 5 examples are included, shown in the interface's language.
- **Spoken replies** (🔇/🔊 in the top bar): with the switch on, the device reads Claude's replies aloud and announces when it needs a decision. It's off by default and turned on per device. It uses only local voices, so the text doesn't leave your network.
- **Alert when long tasks finish:** when a task lasts more than 30 s (configurable: always, 30 s, 1, 2 or 5 min, or never), a tone different from the decision one sounds and the "✅ Claude finished" notification arrives (or "⚠️ finished with an error") with its duration. The notification closes by itself when you return to the app.

  Configured in **☰ → 🔔 Alerts**. See [Notifications on the phone](#notifications-on-the-phone).

## Installation

**In one step** (macOS and Linux):
```bash
git clone https://github.com/cesar-villalobos/mando.git ~/mando && cd ~/mando && ./install.sh
```
**Windows** (PowerShell):
```powershell
git clone https://github.com/cesar-villalobos/mando.git $HOME\mando; cd $HOME\mando; .\install.ps1
```
(if PowerShell won't run scripts: `powershell -ExecutionPolicy Bypass -File .\install.ps1`)

The installer looks for Python 3.10 or newer, creates the `.venv` environment, installs the dependencies and opens a four-step **guided setup** (in your system's language):
1. **Checks the computer:** Python, claude-agent-sdk, Claude Code, Codex and git.
2. **Creates the `.env`:** asks for the project folder, the folders you'll be able to pick from the phone and the port. If your terminal has gateway or proxy variables (`ANTHROPIC_BASE_URL`, `HTTPS_PROXY`…), it offers to copy them, so autostart sees them too. It doesn't show their values, and the file is readable only by your user. If you already have a `.env`, it leaves it as is.
3. **Voice dictation (optional):** installs Whisper on the PC.
4. **Autostart:** Mando starts by itself when you log in.

At the end it shows the **QR code** to open Mando on your phone.

It can be run again to **update** (after `git pull`): it reinstalls the dependencies and keeps your configuration. The guided setup can also be opened with `python server.py --setup`. To use it without questions, for example in a script: `./install.sh --yes --folder ~/projects/app --port 8765` (`--no-autostart` to skip autostart, `--voice` to install dictation). The Spanish names work too (`--si --carpeta --puerto --sin-inicio --voz`), and `server.py` accepts `--setup`, `--show-access`, `--install-autostart`, `--remove-autostart`, `--autostart-status` and `--disable-2fa`.

<details><summary>Manual installation, step by step</summary>

```bash
git clone https://github.com/cesar-villalobos/mando.git ~/mando && cd ~/mando
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # just claude-agent-sdk, python-dotenv and qrcode
cp .env.example .env && chmod 600 .env   # adjust CLAUDE_WORKDIR and ALLOWED_ROOTS
python server.py
```
</details>

**MCP servers:** Mando uses the ones you already have configured in Claude Code. To add one, do it as usual:
```bash
claude mcp add --transport http --scope user <name> <url>
claude    # /mcp → <name> → authenticate, if asked
```
You can also declare servers just for Mando with `MCP_SERVERS` in `.env` (JSON, see `.env.example`). On the cards, each MCP tool appears as "🧩 server · tool", and with rules you can approve or block a whole server (for example `mcp__myserver__*`).

## Usage
```bash
python server.py
```
The terminal shows the address (and a QR code) with the token included, for example:
```
http://192.168.1.20:8765/?token=Xk3…
```
Open it on your phone, connected to **the same Wi-Fi network**. The token is saved in a cookie, so next time `http://192.168.1.20:8765` is enough.

**On the PC itself, use `http://127.0.0.1:8765`** (the terminal shows that address too). On corporate computers, the browser often sends network addresses, like `192.168.x.x`, through the company proxy, and the proxy delays updates. `127.0.0.1` goes direct.

Tip: on the phone use *Add to Home Screen* to open it like an app.

### Autostart
To have the server start by itself every time you log in to the PC, without opening a terminal:
```bash
python server.py --install-autostart    # with the same Python or virtual environment you use every day
```
It uses each system's own mechanism and **doesn't ask for administrator permissions**:

| System | How | Where |
|---|---|---|
| Windows | Task Scheduler task, only for your user and without a window | "Task Scheduler" → `Mando` |
| macOS | LaunchAgent | `~/Library/LaunchAgents/com.mando.server.plist` |
| Linux | systemd user service | `~/.config/systemd/user/mando.service` |

Details:
- If the server crashes, it restarts by itself.
- The log goes to `~/.mando.log`, readable only by your user and rotated automatically. **The token isn't written to the log.**
- To see the link with the token and the QR code whenever you want to connect a new device: `python server.py --show-access`.
- `python server.py --autostart-status` shows whether it's installed and running. `python server.py --remove-autostart` turns it off.
- If you run `python server.py` by hand while the automatic one is running, it tells you the port is already in use.
- On Linux, to have it start even if you don't log in: `loginctl enable-linger $USER`.

> **Important:** autostart doesn't see the variables you define in the terminal (for example, the gateway or proxy ones in your `~/.bashrc` or `~/.zshrc`). When installing, it tells you which ones are missing from `.env`, showing only the names: copy them to `.env` and restart the service. What's in Claude Code's configuration (`~/.claude/settings.json`) works the same.

## Codex (experimental)
Besides Claude Code, a tab can use **Codex**, OpenAI's coding agent. When creating the tab (＋) the **Agent** selector appears, if Codex is installed on the PC. Tabs with Codex show the "Codex" label.

**Requirements:**
- Codex CLI installed (the `codex` command) and signed in (`codex login`, or an API key).
- With a corporate gateway, the provider is configured in Codex (`~/.codex/config.toml`), just like in the terminal.
- Codex doesn't use Claude's proxy or certificate (`CORP_PROXY`, `CORP_CA_BUNDLE`, nor `HTTPS_PROXY` or `SSL_CERT_FILE` from the environment): with a proxy meant for the Claude gateway it failed with "workspace routing discovery failed". If Codex needs its own proxy, set it with `CODEX_PROXY`, `CODEX_NO_PROXY` and `CODEX_CA_BUNDLE`.
- If `codex` isn't on the PATH, or you want another command, use `CODEX_CMD` (default `codex app-server`).

**How it works:** Mando launches `codex app-server` and talks to it directly, with no other dependencies. What Codex asks to approve goes through the **same cards and rules** as with Claude Code: commands appear as "💻 Run command" and file changes as one card per file, with its diff. The queue, live text, summary of changes, search, export, scheduled tasks and Web Push also work.

**Modes with Codex:** 🛡️ Ask uses its strictest policy (`untrusted`). ✏️ Accept edits lets it edit in the folder without asking (`on-request`). 📋 Plan only removes its write permission (`read-only`). The change applies from the next message. They can be forced with `CODEX_APPROVAL_POLICY` and `CODEX_SANDBOX`.

**Differences from Claude Code:**
- What Codex runs without asking for approval, according to its policy, doesn't go through Mando's rules. That's why the "Ask" mode uses the strictest policy.
- It doesn't show the cost in US$: it records tokens, and the spending limit doesn't count them.
- **"/" commands** with autocomplete, like with Claude: `/review` (the uncommitted changes; with a branch, against that branch; with a commit, that commit), `/compact`, `/init` (creates an AGENTS.md) and the skills Codex finds for the folder (invoked as `$name`).
- No plan card. Screenshots and text files yes: screenshots are passed as private temporary files that are deleted when the task ends.
- **Resume conversation** (☰) lists Codex's conversations for the tab's folder. Each tab also resumes its own when restarting.
- **Models:** when you open 🧠 Model, Mando asks Codex which ones are available. To set the list by hand, use `CODEX_MODELS`, for example `default,gpt-5-codex`.
- It shows each task's tokens, but not the cost: Codex doesn't report it.

It's experimental: the tests use a simulated Codex that speaks the same protocol. If something doesn't work with your Codex version, the server log shows the details.

## Voice instructions
Tap 🎤, speak and tap again to finish (2 minutes max). The text is added to the box so you can review it before sending.

There are two ways to transcribe:

| | Whisper on your PC (recommended) | Browser dictation |
|---|---|---|
| Where the voice is processed | On your PC, without internet | On Google's (Chrome) or Apple's (Safari) servers |
| Installation | `pip install -r requirements-voz.txt` | Nothing |
| Speed | A few seconds after you stop talking | Live text while you speak |

By default Whisper is used if installed. If it isn't, the button offers browser dictation and **warns you first** that the voice goes to the internet. In ☰ → 🎤 Voice you choose, per device, "Automatic", "Whisper only" (never uses the browser) or "Browser".

**Install Whisper:**
```bash
pip install -r requirements-voz.txt
```
The first time you dictate, the model is downloaded (`base`, ~150 MB). After that it works without internet. If your company's proxy blocks the download, get the model on another network and put its folder in `WHISPER_MODEL`.

**Requirements:**
- The browser's microphone requires HTTPS (or `127.0.0.1` on the PC itself). See [Notifications on the phone](#notifications-on-the-phone) to set up the certificates.
- On iPhone, Safari asks for microphone permission the first time.

**Configuration** (in `.env`, all optional): `VOICE_ENGINE` (`auto`, `whisper`, `browser` or `off`), `WHISPER_MODEL` (`tiny`, `base`, `small`…; `small` understands better but is slower), `WHISPER_LANGUAGE` (`es`; devices with the interface in Spanish or English send their language and Whisper uses it), `VOICE_MAX_MB` (8).

The audit log records each dictation (size and duration), but not the text or the audio. The audio is deleted as soon as it's transcribed.

### Listen to the replies
The 🔇/🔊 button in the top bar turns on reading aloud **only on that device**. It's off by default: you can have it on on your phone while driving or walking and off on the PC.

- It reads Claude's new replies, without the Markdown symbols. Code blocks are announced as "code block", instead of being read.
- If a reply is very long, it reads the beginning and says it continues on screen.
- With "Also announce decisions and questions", it says "Claude needs your approval" or "Claude has a question" when a card appears.
- Turning off the switch or sending a new task stops it instantly.
- Reloading the page doesn't reread the history.

It uses the device's own speech synthesis, with nothing to install, and prefers voices in the interface's language. **Only local voices are used**: Chrome also offers online voices ("Google US English") that send the text to Google's servers, and those are discarded. Voice, speed and announcements are adjusted in ☰ → 🎤 Voice.

On iPhone, Safari only speaks while the page is open on screen. With "Screen on while working" (☰ → 🔔 Alerts), it keeps reading while Claude works.

## Notifications on the phone
**Sound** always works with the page open. The first time, tap **Turn on** in the top bar: browsers only allow sound after a tap.

**System notifications** require HTTPS:
- **On the PC:** open `http://127.0.0.1:8765`. Browsers treat `127.0.0.1` as secure, so they work there without doing anything else.
- **On the phone:** you need HTTPS with a certificate the phone trusts. It's set up only once:

### 1. Generate certificates (on the PC)
```bash
./gen-certs.sh            # detects your IP; or give it: ./gen-certs.sh 192.168.1.20
```
Then add these lines to `.env` and restart `server.py`:
```
TLS_CERT=./certs/server.crt
TLS_KEY=./certs/server.key
CA_CERT=./certs/ca.crt
```
The CA (`certs/ca.key`) exists only on your PC and never leaves it. If the PC's IP changes, run the script again: the CA is reused and doesn't have to be reinstalled.

### 2. Install the CA on the phone
Open `https://<PC-IP>:8765/ca.crt` on the phone. That one time, accept the certificate warning.

**Android**
1. The file downloads.
2. Go to *Settings → Security → More security settings → Encryption & credentials → Install a certificate → CA certificate*. The exact path varies by manufacturer; search for "certificate" in Settings.
3. Pick `mando-ca.crt`.
4. Open `https://<PC-IP>:8765`: the warning no longer appears. Tap **Turn on** and allow notifications.
5. Optional: in Chrome's menu, *Add to Home screen*, to open it as an app.

**iPhone (iOS 16.4 or later)**
1. Safari offers to download a profile: accept.
2. Go to *Settings → General → VPN & Device Management* and install the "Mando CA local" profile.
3. Go to *Settings → General → About → Certificate Trust Settings* and turn on full trust for that CA.
4. In Safari, tap *Share → Add to Home Screen*. On iPhone, web notifications work **only** as a home screen app.
5. Open the app from the icon, tap **Turn on** and allow notifications.

If it's a corporate phone with device management (MDM), it may not let you install the CA.

### Limitations of regular notifications
- Regular notifications are generated on your local network, without going through Google's or Apple's servers. The trade-off is that **they only work while the browser keeps the page alive**.
- With the phone locked for a long time, the system freezes the page and alerts don't arrive until you open it again. To avoid that, keep **Screen on while working** enabled (☰ → 🔔 Alerts) or use alerts with the app closed.

### Alerts with the app closed (Web Push, optional)
In ☰ → 🔔 Alerts → **📲 Alerts with the app closed**, turn them on on each device. They arrive even if you close the app or lock the phone: "Claude needs your decision" and "Claude finished" or "finished with an error" (tasks over `PUSH_DONE_AFTER` seconds, 30 by default; failed ones always alert). They arrive in the language of each device's interface.

**What goes to the internet:** to reach a phone with the app closed, the alert has to go through the browser's notification service (Apple, Google, Mozilla or Microsoft). That's why:
- They're **off** until you turn them on on each device, and they're turned off for the whole PC with `PUSH=0`.
- The alert is **end-to-end encrypted** (RFC 8291): the push service can't read it.
- It's also **generic**: it only says there's a decision or that a task finished (successfully or with an error) and, in that case, two numbers: how long it took and how many files it changed. It doesn't include commands, file names, text, the tab name or the folder. The details are seen when you open the app, on your local network. It doesn't come with Approve/Reject buttons either, because you can't see what's being approved.
- The PC only sends to known push services, never to other addresses. It uses `CORP_PROXY` and `CORP_CA_BUNDLE` if configured.
- If the device has the app open, the page alerts you and the push isn't sent.
- When you close a device from 🔐 Security, it stops receiving alerts. The audit log records when they're turned on, off and tested.

Requirements:
- HTTPS with the local CA installed on the phone (see above).
- The PC needs internet access, direct or through the proxy. If the office network blocks it, alerts don't arrive and everything else keeps working.
- On iPhone: iOS 16.4 or newer, and the app added to the home screen and opened from there.
- On iPhone, notifications don't have Approve/Reject buttons: tapping them opens the card.
- By default, the notification shows only the type of action and the file, not the full command, because it's visible on the lock screen. This can be changed in "Details in the notification".

## Remote access with a VPN
To use it away from home, use a Raspberry Pi (or a PC) as a Tailscale bridge to your local network. From your phone you open the same private address as always and the startup QR code works the same. No port is opened on the router: the server only accepts connections from private networks. Step-by-step guides (in Spanish):
- **[With a Raspberry Pi](docs/vpn-tailscale.md)** (recommended)
- **[With a PC or Mac](docs/vpn-tailscale-pc-mac.md)** (Windows, macOS, Linux), as a bridge at home or as a client from a laptop

## Code structure
`server.py` is just the entry point; the code is in the `mando/` package, organized in layers (each module imports only from the ones above it):

| Module | What it does |
|---|---|
| `config.py` | Environment variables and `.env` |
| `state.py` | State on disk: token, folder, Claude session, mode, rules and 2FA |
| `audit.py` | Audit log (JSONL) and its search |
| `hub.py` | Events to the browsers and persistent history |
| `sessions.py` | Each device's sessions |
| `totp.py` | Second factor (RFC 6238) |
| `rules.py` | Pattern-based approval rules |
| `diff.py` | Diff of edits for the cards |
| `decisions.py` | Pending decisions and how they're resolved |
| `agent.py` | Tabs: queue, decision cards, rules, live bubbles, summary of changes and cost (without knowing which agent is behind it) |
| `engines/base.py` | Common contract for engines: what each agent asks for and delivers |
| `engines/claude.py` | Claude Code engine (claude-agent-sdk) |
| `engines/codex.py` | Codex engine (experimental): `codex app-server` over JSON-RPC |
| `claude_sessions.py` | Claude Code's saved sessions and allowed folders |
| `auth.py` | IP filter, attempt limits, token and cookies |
| `api.py` | API used by the interface (`/api/send`, `/api/decide`, `/api/cmd`) |
| `web.py` | HTTP server: login, pages, SSE and long-polling |
| `templates.py` | Frequent instruction templates |
| `jira.py` | Jira link configuration |
| `usage.py` | Cost and usage log per task |
| `updates.py` | New version notice (latest release on GitHub) |
| `export_md.py` | Conversation to Markdown |
| `budget.py` | Monthly spending limit |
| `changes.py` | Summary of the files each task changed, and undoing them |
| `gitops.py` | Files to mention with @, and commit, push and PR from the summary of changes |
| `push.py` | Web Push: encryption, VAPID, subscriptions and sending generic alerts |
| `rule_suggest.py` | Suggest rules after repeated approvals |
| `schedules.py` | Scheduled tasks |
| `daily.py` | Daily summary |
| `backup.py` | Export and import the configuration |
| `attachments.py` | Validation of attached screenshots and image blocks for Claude |
| `voice.py` | Local voice transcription with Whisper |
| `autostart.py` | Autostart (Task Scheduler, LaunchAgent, systemd) |
| `instalar.py` | Guided setup (`--configurar`): `.env`, voice, autostart and QR |
| `app.py` | Startup, banner with QR and command-line options |

Files at the root of the repository:

| File | What it does |
|---|---|
| `install.sh` | One-step installation on **macOS and Linux**: looks for Python 3.10 or newer, creates the `.venv` environment, installs `requirements.txt` and opens the guided setup (`server.py --setup`). Run it again to update, without losing your configuration. The options it receives (`--si`, `--carpeta`, `--puerto`, `--sin-inicio`, `--voz`) are passed to the guided setup. |
| `install.ps1` | The same for **Windows** (PowerShell): uses the `py -3` launcher or `python`, creates `.venv\` and installs the dependencies. If PowerShell blocks scripts: `powershell -ExecutionPolicy Bypass -File .\install.ps1`. |
| `server.py` | Entry point: starts the server and has the command-line options (`--configurar`, `--mostrar-acceso`, `--instalar-inicio`…). |
| `ui.html` | The interface: a single page, with no dependencies. |
| `i18n.js` | The interface in English: the dictionary and what applies it (also on the login page). |
| `sw.js` | Service worker: notifications and alerts with the app closed. |
| `manifest.webmanifest`, `icon.svg` | To install Mando as an app on the phone. |
| `gen-certs.sh` | Generates the local CA and the certificate for HTTPS. |
| `.env.example` | Configuration template; the guided setup creates your `.env` from it. |
| `requirements.txt`, `requirements-voz.txt`, `requirements-dev.txt` | Dependencies: the basic ones, Whisper dictation and development. |
| `scripts/pruebas.py` | Runs all the tests in parallel. |
| `vpn/`, `docs/` | Tailscale bridge and guides for connecting through a VPN. |

**How the translation works:** texts are written in Spanish in `ui.html` and on the server. With the interface in English, `i18n.js` translates them in the browser by exact match, or by a pattern with `{0}`, `{1}`… for the variable parts. What the user writes and what the agent answers (chat messages, code, diffs) is never touched. If you add a text to the interface, add its translation to the dictionary in `i18n.js`; `tests/test_idioma.py` checks the dictionary and the menu.

## Tests
The project has automated tests that use a **simulated Claude Code** (`tests/fake_claude.py`), so they don't need Claude Code, the gateway or a connection:

| File | What it tests |
|---|---|
| `test_unit.py` | IP filter (private networks only), login limits, history |
| `test_api.py` | Login, CSRF, full flow of permissions and questions, stop, public files, SSE |
| `test_sesiones.py` | Parallel sessions: two tasks at once, decisions and stop per session, create, rename, close, limit, persistence and migration |
| `test_tls.py` | `gen-certs.sh` certificates and HTTPS with the local CA |
| `test_static.py` | JavaScript, service worker and certificate script syntax |
| `test_arranque.py` | Autostart on Windows, macOS and Linux, variable warning, log without token, `--mostrar-acceso`, the token in a new installation and port in use |
| `test_capturas.py` | Screenshots: sending to Claude, only thumbnails in the history and validation (type, content, size, count) |
| `test_comandos.py` | "/" commands: Claude Code's list, normalization and query when changing folders |
| `test_cola.py` | Message queue: order, remove, stop, limit, per tab and restart |
| `test_modelo.py` | Model per tab: list, live change, persistence and configurable list |
| `test_costo.py` | Cost and usage: log without the task text, totals by period, tab and model |
| `test_version.py` | New version notice: comparison, state, turning off and no connection |
| `test_respaldo.py` | Backup: export without secrets, import on another computer, repeat without duplicating, replace and validate |
| `test_exportar.py` | Export to Markdown: format, options, code escaping and only the requested tab |
| `test_limite.py` | Spending limit: warning, pausing new and queued tasks, continue this month, validation and current month |
| `test_cambios.py` | Summary of changes: git (including what was done with commands and without previous changes), outside git, binaries and off |
| `test_push.py` | Web Push: encryption with the RFC 8291 vector, VAPID signature, only known push services, generic alert and who it's sent to |
| `test_sugerir_reglas.py` | Suggested rules: what's suggested and what never is, threshold, "not now", "don't suggest again" and full flow |
| `test_adjuntar_texto.py` | Text files: validation, secrets, format for Claude, that it reaches Claude and that it isn't kept in the history or the audit log |
| `test_programadas.py` | Scheduled tasks: next run, validation, running on time, run now and missed runs |
| `test_resumen_diario.py` | Daily summary: counts per tab, only the current day, no text, when it's sent and configuration |
| `test_codex.py` | Codex engine against a simulated Codex: full turn, approvals, rules, stop, failures, modes and summary of changes |
| `test_motores.py` | Engine layer: a tab works with any engine that fulfills the contract |
| `test_jira.py` | Jira links: configuration, validation and `.env` values |
| `test_plantillas.py` | Templates: examples, editing, validation, order, limit and persistence |
| `test_voz.py` | Voice: engine according to the configuration, transcription with simulated Whisper, limits and audio protection |
| `test_totp.py` | Second factor: RFC 6238 vectors, activation, login with form and with link/QR, code reuse, recovery |
| `test_recordado.py` | Resuming the session: remembered device (once, expired, cancelled when closing or rotating, with 2FA), reasons on the sign-in page, QR code without duplicate sessions and saving the token in the password manager |
| `test_emparejar.py` | Adding a device with a one-time QR code (once, cancelled, with 2FA, in the browser) and "Retry" on failed tasks |
| `test_idioma.py` | English interface: dictionary, menu, language by browser and from the menu, login, variable texts, dictation and push alerts |
| `test_browser.py` | In real Chromium: sync between tabs (one with SSE blocked), work indicator, sound, notifications with buttons, delete history, turn on 2FA, voice dictation, spoken replies, templates across devices, command autocomplete, Jira links, attached screenshots, parallel sessions and dialogs on short screens |

To run them on your computer:
```bash
pip install -r requirements-dev.txt
python -m playwright install chromium     # once
python3 scripts/pruebas.py                # all, in parallel (one process per core; ≈3 min with 2 cores)
python3 scripts/pruebas.py -m browser     # only the browser ones (also -k to filter by name)
pytest                                    # all in a single process (≈7 min)
pytest -m "not browser"                   # only the fast ones
```
`scripts/pruebas.py` needs nothing extra: it splits the tests among several pytest processes, each with its own browser and servers on free ports.
The tests don't read your `.env` or use your proxy.

On GitHub they run by themselves on every push to `main` and `develop` and on every pull request, including those from forks (`.github/workflows/pruebas.yml`). To test a branch without opening a PR: *Actions* tab → *Pruebas* → **Run workflow**.

## Security
- **Access token** of 32 random characters. After 10 failed attempts, that IP is blocked for 10 minutes.
- **Private networks only** (`ALLOWED_NETS`): connections from public IPs are always rejected; from outside your home you get in through the [VPN](#remote-access-with-a-vpn). To restrict it to your home only: `ALLOWED_NETS=192.168.1.0/24`.
- **Attempt limit:** besides the per-IP limit, 30 failures across all IPs (`GLOBAL_FAIL_LIMIT`) block login for 15 minutes. Sessions already open keep working.
- **Cookie** `HttpOnly` and `SameSite=Strict`, with protection against cross-site requests (CSRF) and security headers.
- **Per-device session** (☰ → 🔐 Security): you see each connected device with its IP and last activity, and you can close one or all the others. The device is disconnected instantly. Each session lasts `SESSION_DAYS` days (30 by default) and the PC stores only its fingerprint (SHA-256), never the cookie.
- **Remembered device:** if a device loses its session (it expired, the browser deleted the cookie…), it resumes it by itself, without the token. For that it keeps a key separate from the cookie, which works only once: it changes on every use, so a stolen copy stops working as soon as it's used (and the legitimate device asks for the token, saying why). With 2FA it also asks for the code. It expires after `DEVICE_DAYS` days without use (30; 0 = off), and is cancelled when that device is closed, when you sign out or when the token is rotated. In ☰ → 🔐 Security they're marked "remembered".
- **Add a device** (☰ → 🔐 Security → "📲 Show QR code for another device"): a signed-in phone shows a **one-time** QR code and link that expire in 5 minutes, to sign in from a laptop or another phone without looking for the token. With 2FA it also asks for the code. Closing the QR code cancels it, and the audit log records who created it and which device used it.
- **Save the token in the password manager** (☰ → 🔐 Security → "🔑 Save the token on this device"): the browser offers to save it in iCloud Keychain, Google or your password manager, with the username "Mando". The sign-in page fills it in too. That way, if a device loses its session, you can sign in without having the token at hand.
- **The sign-in page says why** it asks for the token: the session was closed from another device, it expired, the token was rotated or the PC doesn't recognize it. On iPhone it reminds you that the home screen app and Safari keep separate sessions. Opening the link or QR code again on a device that already has a session doesn't open another one.
- **Rotate the token** from the same panel: generates a new one and closes the other sessions. If you set `ACCESS_TOKEN` in `.env`, change it there.
- **Audit log:** every sign-in (successful or failed), task, decision, rule and command Claude runs goes into `~/.mando-audit.jsonl`, readable only by your user. It's viewed and filtered from ☰ → 🔐 Security → *View log*, and can be downloaded. It's rotated when it reaches `AUDIT_MAX_MB` (5 MB).
- **Web Push** (optional, off by default on each device): it's the only thing that goes to the internet, encrypted and without task details. See [Alerts with the app closed](#alerts-with-the-app-closed-web-push-optional).
- **Stopping it:** Ctrl+C closes the port and it's no longer accessible.

### Second factor (2FA)
Optional, recommended if you use the VPN or share the network with other people. With 2FA, signing in requires the token **and** a 6-digit code from an authenticator app (Google Authenticator, Microsoft Authenticator, Aegis, 1Password…). It works without internet: the code is calculated on the phone from the time.

1. ☰ → 🔐 Security → **Turn on 2FA**.
2. Scan the QR code with the app, or type the key manually. On the phone you can also tap "open in the app".
3. Enter the code the app shows. Sessions on other devices are closed and will have to sign in with a code.

Details:
- The link or QR code with the token no longer gives direct access: it opens the page and asks for the code.
- Each code works only once, and the phone's and PC's clocks must be right (±30 s is tolerated).
- Turning it off asks for a current code.
- **If you lose your phone**, stop the server on the PC and run `python server.py --disable-2fa`. Then turn it on again with the new phone.

### If you're on the office network
- The office network is also "local": your coworkers would be on the same network. Use HTTPS and restrict `ALLOWED_NETS` to your subnet, or use it only from home.
- Many corporate computers block incoming connections with their firewall or security software (EDR). If the phone can't connect, that's probably why. Opening a port may require IT approval.
- Some Wi-Fi networks (guest or corporate) have **client isolation**: devices can't see each other. In that case use your phone's hotspot or your home network.

## Common problems
| Symptom | Solution |
|---|---|
| The phone doesn't load the page | Make sure both are on the same network. Check the PC's firewall (macOS: Settings → Network → Firewall; Windows: allow Python on private networks) |
| "Rechazada conexión… fuera de ALLOWED_NETS" in the terminal | Add your network to `ALLOWED_NETS` |
| A device doesn't update | Check the dot in the top bar. If it's 🔴, it reconnects by itself in a few seconds. On the PC use `127.0.0.1` instead of the network IP |
| The iPhone asks for the token even though you had signed in | The home screen app and Safari keep separate sessions: a QR code scanned with the camera opens in Safari. Open Mando from the icon (and save the token in the keychain from ☰ → 🔐 Security) |
| It stays on ⏳ and doesn't move | There's probably a decision card waiting: scroll to the end of the chat |
| `SSL: CERTIFICATE_VERIFY_FAILED` in Claude's replies | Set `CORP_CA_BUNDLE` (it's Claude's connection to the gateway, not the phone's) |

## License
[MIT](LICENSE). Use it at your own risk: see the [security notice](#mando-local-network) and [SECURITY.md](SECURITY.md).

Independent project, not affiliated with Anthropic. "Claude" and "Claude Code" are trademarks of Anthropic.
