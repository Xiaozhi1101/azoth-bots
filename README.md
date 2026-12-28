# Azoth Bots

**English** · [简体中文](README.zh-CN.md)

See whether ChatGPT, Codex and Claude Code are working, done or waiting for you, on the small OLED of
your ROG Azoth keyboard.

### [⬇ Download for Windows](https://github.com/Xiaozhi1101/azoth-bots/releases)

![The keyboard screen in four situations](docs/preview.gif)

> **Beta.** Tested on one ROG Azoth (USB and 2.4 GHz) with Windows 11. This is an unofficial hobby
> project, not affiliated with or endorsed by ASUS, OpenAI or Anthropic.

## What it does

- **Follows the app you use.** The ChatGPT app shows ChatGPT and Codex side by side. The Claude app
  shows Claude Code.
- **Tells you when the other app needs you.** A tag such as `CODEX!` flashes at the top.
- **USB and 2.4 GHz**, switching automatically.
- **Goes dark after 10 minutes** without keyboard or mouse input, to spare the OLED. It lights up when
  you return, or for 5 minutes when something needs you.
- **Shows the battery** while charging, or at 20% or less.

| Screen | Meaning |
|---|---|
| `Working` | Generating a reply or running a task |
| `Approve?` | Waiting for your permission |
| `Reply?` | Waiting for your answer |
| `Done` | Finished; shown for up to 5 minutes |
| `Error` / `Stopped` | Failed / interrupted |
| `Idle` / `Ready` | Nothing running |
| `Offline` | The app is closed or cannot be read |

[See every state](docs/states.png)

## Before you install

- **Only the original ROG Azoth is supported**: USB ID `0B05:1A83`, or the ROG Omni receiver
  `0B05:1ACE`. The Azoth X, Azoth Extreme and other keyboards are not. The program does not write to
  devices it does not recognize. Bluetooth is not supported.
- **It replaces your custom OLED picture or animation.** The old one cannot be read back from the
  keyboard, so keep the original file.
- Armoury Crate can overwrite the screen while its OLED page is open. Close that page if they conflict.

## Install

1. Download the zip from [Releases](https://github.com/Xiaozhi1101/azoth-bots/releases) and extract it to a folder that you will keep.
2. Run `AzothBots.exe`. The download is not code-signed, so Windows SmartScreen may warn you. Only
   continue if you got it from this repository and the SHA-256 matches; otherwise build it yourself.
3. Read the first message and choose OK. If you use Claude Code, it also offers to connect it.
4. For automatic start, click the tray icon (it may be behind the `^` arrow) and choose **Start at login**.

**Update:** quit from the tray, then replace the folder with the new one.

**Uninstall:** choose **Uninstall...** in the tray menu *before* you delete the folder. Otherwise
Claude Code keeps calling a program that no longer exists.

## How it reads the status

Everything stays on your computer. The program makes no network connections and has no telemetry.

| App | Source | Reliability |
|---|---|---|
| Claude Code | Official [hooks](https://code.claude.com/docs/en/hooks), added to `~/.claude/settings.json` only if you agree. The file is backed up first. | Good. Tested with 2.1.358 |
| Codex | Local task records in `~/.codex`, opened read-only | May break when the app updates |
| ChatGPT app | Session times in the app's local database, its log, and its button names through Windows accessibility | May break when the app updates |
| ChatGPT in a browser | Button names in the visible tab | Chinese or English interface only |

Status records and the log are kept in `~/.azoth-bots`. They contain states and hashes, not prompts
or replies. Error messages in the log can include file paths, so check it before you share it. To find questions waiting for you, the program does read Codex's session files,
but it keeps only whether one is waiting.

## Known limits

- Claude **chat** gives no status signal, so the Claude page shows Claude Code only.
- After you approve something in Claude Code, `Approve?` stays until that step finishes.
- `Done` means the turn ended, not that the answer is correct.
- Drawing a new picture makes the screen blink briefly.
- The status icons at the sides of the screen are drawn by the keyboard and may stay lit when it is dark.

## Build from source

With 64-bit Python 3.13 on Windows:

```powershell
powershell -ExecutionPolicy Bypass -File tools\build.ps1
```

The zip is written to `dist`. To run the tests, which never touch a keyboard or your real settings:

```powershell
.venv-build\Scripts\python.exe -m unittest discover -s tests
```

| File | Purpose |
|---|---|
| `src/app.pyw` | Tray icon and main loop |
| `src/azoth.py` | Keyboard protocol |
| `src/pixels.py` | Everything drawn on the screen |
| `src/attention.py` | Alert and screen-off rules |
| `src/sources.py`, `src/desktop_status.py`, `src/Controls.cs` | ChatGPT and Codex status |
| `src/claude_hook.py`, `src/claude_setup.py`, `src/claude_source.py` | Claude Code status |

When reporting a problem, include the keyboard firmware version and the relevant lines of
`~/.azoth-bots/azoth-bots.log`.

## Credits and license

The keyboard protocol comes from the documentation of [OpenAzoth](https://github.com/albzO/OpenAzoth).
See [third-party notices](THIRD_PARTY_NOTICES.md). Released under the [MIT License](LICENSE).
