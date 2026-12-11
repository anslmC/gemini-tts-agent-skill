# Gemini TTS Agent Skill

## 1. Overview

`gemini-tts-agent-skill` turns text into expressive WAV voice narration using
the Gemini 3.8 Flash TTS model. The repository root is itself the installable
Agent Skill: cloning this one repository gives your AI coding agent both the
skill instructions and the bundled Python TTS implementation. There is no
separate installer and no separately installed module — installing the skill
always means cloning the **entire repository folder**. Never copy only
`SKILL.md`.


**Hear it:** [Listen to the sample voiceover](demo/sample-voiceover.mp4)
(13.3 seconds, generated with the bundled module — speaker `Kore`, style
`cheerful and friendly`): (adapt the invocation syntax to your agent; see [Usage](#5-usage)):
```text
/gemini-tts-agent-skill Generate a short, friendly voiceover with the Kore voice and a cheerful and friendly style. Narrate exactly: "Welcome to Gemini TTS Agent Skill. Generate expressive, natural-sounding voice narration directly through your AI coding agent. Just describe what you want to hear, and let the skill handle the rest." Save it as sample-voiceover.wav.
```
https://github.com/user-attachments/assets/3ae7fe90-0f8a-4533-89ff-62223b540f60

> **First-timers — where does the file go, and what does a re-run cost?**
> By default the WAV lands in `<skill-folder>/gemini-tts-module/audio output/`
> (an absolute path beside the bundled module, whatever directory you run
> commands from); through the skill the agent reports the exact absolute path
> when it finishes. And re-running the *same line in the same voice* does not
> spend another API call: generations are cached locally by text + voice +
> style (+ model), so a re-run just copies the cached WAV — even to a new
> filename. See [§8](#8-configuring-the-audio-output-directory) and the
> caching note there; `--no-cache` (CLI) forces a fresh call.

## 2. Features

The root `SKILL.md` (skill name `gemini-tts-agent-skill`, invocation
`/gemini-tts-agent-skill` where the host supports that syntax) teaches an
agent to:

- locate the bundled module relative to its own location;
- check that Python and the module's dependency are available, and install
  the dependency from the bundled `requirements.txt` if it is missing;
- check that Gemini API configuration exists, without ever asking for a key
  in chat;
- gather only the missing generation inputs (text, speaker, and optional
  style, expression, filename, or destination);
- read the bundled documentation before choosing speakers, styles, or tags;
- run the bundled `tts.py` CLI (never reimplement synthesis);
- verify the generated WAV exists and is non-empty, and report its final
  absolute output path;
- reuse the local generation cache: re-running the identical text + voice +
  style (+ model) copies the cached WAV instead of spending another API
  call (the CLI result reports `"cache": "hit"`).

The bundled module in `gemini-tts-module/` contains the complete Python
implementation: `tts.py` (the CLI), `requirements.txt` (pinned
`google-genai==3.8.0`), `.env.example`, `docs/` (`arguments.md`,
`speakers.md`, `styles.md`, `expressions.md`), and `audio output/` for
generated WAVs (git-ignored). Its behavior is unchanged by the packaging.

## 3. Repository structure

```text
gemini-tts-agent-skill/
├── SKILL.md
├── README.md
├── demo/
│   └── sample-voiceover.wav
└── gemini-tts-module/
    ├── tts.py
    ├── requirements.txt
    ├── .env.example
    ├── docs/
    │   ├── arguments.md
    │   ├── speakers.md
    │   ├── styles.md
    │   └── expressions.md
    └── audio output/
```

**Folder-naming requirement.** Every installation must preserve this layout:

```text
skills/
└── gemini-tts-agent-skill/
    ├── SKILL.md
    ├── README.md
    └── gemini-tts-module/
```

The folder installed into your agent's skills directory must be named
`gemini-tts-agent-skill`, and the skill metadata must remain
`name: gemini-tts-agent-skill`. Do not rename either — several agents require
the folder name and the frontmatter `name` to match, and the skill resolves
the bundled module from its own folder.

## 4. Installation

First decide the scope, then find your agent in the table:

- **Global (user-level)** — clone into your home directory's skills folder.
  The skill is then available in every project on that machine.
- **Project-specific** — clone into a skills folder inside your project's
  root (same style of path, relative to the project). The skill is available
  only in that project, and you can commit it so your team gets it too.

In both cases the command is the same shape — only the destination parent
directory changes:

```powershell
git clone https://github.com/anslmC/gemini-tts-agent-skill "<skills-dir>\gemini-tts-agent-skill"
```

### 4.1 Agent compatibility table

Paths below were checked against each agent's official documentation (links
in §4.4). `~` means your home directory (`$env:USERPROFILE` on Windows).

| Agent | Global installation | Project-specific installation |
|---|---|---|
| OpenCode | `~/.config/opencode/skills/` | `.opencode/skills/` |
| OpenAI Codex | `~/.agents/skills/` | `.agents/skills/` |
| Gemini CLI | `~/.gemini/skills/` or `~/.agents/skills/` | `.gemini/skills/` or `.agents/skills/` |
| Hermes Agent | `~/.hermes/skills/` | `.hermes/skills/` (or `.agents/skills/`) |
| Claude Code | `~/.claude/skills/` | `.claude/skills/` |
| Cursor | `~/.cursor/skills/` or `~/.agents/skills/` | `.cursor/skills/` or `.agents/skills/` |
| GitHub Copilot | `~/.copilot/skills/` or `~/.agents/skills/` | `.github/skills/` or `.agents/skills/` |

Compatibility is **not** identical across agents: discovery rules,
trust/permission prompts, and invocation syntax differ (see §4.3 and §5).
Agents change their paths over time — if the skill is not discovered, check
your agent's official skills documentation.

### 4.2 Installation examples

Windows PowerShell — OpenCode, global:

```powershell
git clone https://github.com/anslmC/gemini-tts-agent-skill "$env:USERPROFILE\.config\opencode\skills\gemini-tts-agent-skill"
```

Windows PowerShell — Codex, global:

```powershell
git clone https://github.com/anslmC/gemini-tts-agent-skill "$env:USERPROFILE\.agents\skills\gemini-tts-agent-skill"
```

Project-specific (run from your project root; `.agents\skills\` suits Codex,
Gemini CLI, Hermes, Cursor, or Copilot — swap in your agent's folder from
the table, e.g. `.opencode\skills\`, `.gemini\skills\`, `.hermes\skills\`,
`.claude\skills\`, `.cursor\skills\`, or `.github\skills\`):

```powershell
git clone https://github.com/anslmC/gemini-tts-agent-skill ".agents\skills\gemini-tts-agent-skill"
```

macOS / Linux equivalents (same destinations, `~` paths):

```bash
# OpenCode (global)
git clone https://github.com/anslmC/gemini-tts-agent-skill ~/.config/opencode/skills/gemini-tts-agent-skill

# Codex (global)
git clone https://github.com/anslmC/gemini-tts-agent-skill ~/.agents/skills/gemini-tts-agent-skill

# Project-specific (from your project root)
git clone https://github.com/anslmC/gemini-tts-agent-skill .agents/skills/gemini-tts-agent-skill
```

After cloning, restart your agent (or reload skills, where supported) so it
discovers the new skill, then configure the API key (§6) inside the cloned
folder's `gemini-tts-module/`.

### 4.3 Agent-specific notes

- **OpenCode** — also searches `~/.claude/skills/`, `~/.agents/skills/`,
  `.claude/skills/`, and `.agents/skills/` as compatibility locations. To
  load the skill yourself, mention it as `@gemini-tts-agent-skill`; it is
  also advertised to the model when relevant.
- **OpenAI Codex** — scans `.agents/skills/` from the working directory up
  to the repository root, plus `~/.agents/skills/`. Explicit invocation in
  Codex CLI is via `/skills` or a `$gemini-tts-agent-skill` mention; it can
  also trigger implicitly from the skill description.
- **Gemini CLI** — discovers skills at session start; when a task matches,
  it activates the skill after a confirmation prompt showing the skill's
  directory. Workspace (project) skills under `.gemini/skills/` are only
  loaded from a trusted folder (run `/trust` if needed); user skills under
  `~/.gemini/skills/` are not affected. Check discovery with `/skills list`
  (and `/skills reload` to refresh without restarting).
- **Hermes Agent** — every installed skill is also a slash command
  (`/gemini-tts-agent-skill`). Project skills are **not** auto-loaded from
  an arbitrary repository: run `hermes skills trust` once inside the project
  to enable them. Project skills can also live in `.agents/skills/`, and a
  shared `~/.agents/skills/` can be registered via `skills.external_dirs`
  in `~/.hermes/config.yaml`.
- **Claude Code** — invoke directly with `/gemini-tts-agent-skill`, or let
  Claude load it automatically when your request matches its description.
  Personal skills in `~/.claude/skills/` are for this machine only; they do
  not load in Cowork or cloud sessions (use the ZIP workflow below for
  claude.ai, or commit the skill under a project's `.claude/skills/`).
- **Cursor** — invoke by typing `/` in Agent chat and selecting the skill
  (or attach it with `@`); the agent can also apply it automatically based
  on its description. The frontmatter `name` must match the folder name —
  here both are `gemini-tts-agent-skill`.
- **GitHub Copilot** — supported surfaces include the Copilot app, Copilot
  CLI, cloud agent/code review, and agent mode in VS Code and other IDEs,
  but supported locations and invocation can vary by surface and IDE
  version; Copilot decides from your prompt and the skill description.
  Because this skill runs a Python script, Copilot may ask for tool/shell
  permission before running it (the skill deliberately does not
  pre-approve shell tools). Personal skills in `~/.copilot/skills/` are for
  local sessions; cloud sessions may require the skill in the repository
  (`.github/skills/` or `.agents/skills/`) — per GitHub's docs, check the
  setup guide for your surface.

#### Claude apps (claude.ai) — ZIP upload, not a local clone

Claude's web/app experience does not read folders from your disk. Instead:

1. Enable code execution/file creation for your account (Settings →
   Capabilities; on Team/Enterprise plans an owner may control this).
2. Package the skill folder as a ZIP whose root contains the folder itself,
   named after the skill:

   ```text
   gemini-tts-agent-skill.zip
   └── gemini-tts-agent-skill/
       ├── SKILL.md
       └── gemini-tts-module/
           └── ...
   ```

3. Upload it: go to **Customize > Skills**, click **+**, choose **Create
   skill → Upload a skill** — or, on current UI versions, **Plugins → Add →
   Upload plugin** — select the ZIP, and enable the skill.

Caveats: the ZIP must **never** contain your real `.env`/API key (keys must
not be hardcoded in a skill), and a ZIP upload carries no local files with
it. Generating audio still requires an environment where Python can run,
`google-genai` is available (or installable), and `GOOGLE_API_KEY` is
configured for that environment. If your Claude web environment cannot
provide that, use one of the local CLI agents above instead. The upload
workflow is documented by Anthropic; end-to-end TTS generation inside the
claude.ai sandbox is **unverified**.

### 4.4 Official documentation consulted

- OpenCode: <https://opencode.ai/docs/skills/>
- OpenAI Codex: <https://developers.openai.com/codex/build-skills/>
- Gemini CLI: <https://geminicli.com/docs/cli/skills/>
- Hermes Agent: <https://hermes-agent.nousresearch.com/docs/user-guide/features/skills>
- Claude Code: <https://code.claude.com/docs/en/skills>
- Cursor: <https://cursor.com/docs/skills>
- GitHub Copilot: <https://docs.github.com/en/copilot/how-tos/copilot-on-github/customize-copilot/customize-cloud-agent/add-skills>
- Claude apps: <https://support.claude.com/en/articles/12512180-use-skills-in-claude>

## 5. Usage

The skill's identity is always `gemini-tts-agent-skill`
(`/gemini-tts-agent-skill` where slash commands are supported). Syntax and
automatic triggering depend on the host agent — not every agent uses slash
commands:

| Agent | Explicit invocation | Automatic triggering |
|---|---|---|
| OpenCode | Mention `@gemini-tts-agent-skill` | Yes, when relevant |
| OpenAI Codex | `/skills` picker or `$gemini-tts-agent-skill` mention | Yes, from the description |
| Gemini CLI | Ask for the skill by name (activation asks for your confirmation) | Yes, with a confirmation prompt |
| Hermes Agent | `/gemini-tts-agent-skill` | Yes, also via natural conversation |
| Claude Code | `/gemini-tts-agent-skill` | Yes, from the description |
| Cursor | Type `/`, search the skill name (or `@`-attach it) | Yes, from the description |
| GitHub Copilot | Depends on surface/IDE (slash command in VS Code agent mode); otherwise ask by name | Yes, decides from prompt + description |
| Claude apps | Enable the uploaded skill, then ask by name | Yes, from the description |

Examples (adapt the invocation syntax to your agent):

```text
/gemini-tts-agent-skill Turn this paragraph into a cheerful voice-over: "Welcome back! Today we finally ship it."
```

```text
Use the gemini-tts-agent-skill skill to narrate this intro script in a warm, calm voice, and save it as intro.wav.
```

Without explicit invocation, where automatic triggering is supported, a
plain request is enough:

```text
Turn this text into speech: "The meeting has been moved to Friday."
Create a voice-over of intro.txt with the Kore voice.
Narrate this paragraph in a warm voice.
```

The agent then gathers only missing details (text, speaker, optional style,
expression, filename/destination), reads the bundled docs, runs the CLI,
verifies the WAV, and reports the final absolute path.

**Where the WAV goes by default:** `<skill-folder>/gemini-tts-module/audio
output/<filename>.wav` — inside the skill folder you cloned, regardless of
your current working directory (the skill derives a descriptive filename
from the narration unless you name one; the standalone CLI defaults to
`output.wav`). Say a destination (e.g. "save it to `D:\Voiceovers` as
`intro.wav`") to put it anywhere else; full rules in
[§8](#8-configuring-the-audio-output-directory).

**Re-runs are cached:** generating the identical text with the same voice,
style, expression, and model again copies the cached WAV from
`gemini-tts-module/.tts-cache/` — no new API call, even under a different
filename (the skill's `-2` collision suffix therefore costs nothing extra).
A cache hit doesn't even need an API key configured. Force a fresh call
with the CLI's `--no-cache` flag; delete `.tts-cache/` to clear the cache.

## 6. Configuration

Configuration lives inside the bundled module of your cloned copy — no
separate module installation is required, because the module already arrived
with the repository.

**API key.** The expected location is `gemini-tts-module/.env` (inside the
folder you cloned):

1. If `gemini-tts-module/.env` does not exist, create it by copying the
   template — **never overwrite an existing `.env`**:

   ```powershell
   Copy-Item "gemini-tts-module\.env.example" "gemini-tts-module\.env"
   ```

   ```bash
   cp gemini-tts-module/.env.example gemini-tts-module/.env
   ```

2. Edit `.env` locally so it contains exactly one line in this form:

   ```env
   GOOGLE_API_KEY=your_api_key_here
   ```

   Get a key at <https://aistudio.google.com/apikey>. **Never paste your API
   key into chat.** `.env` is git-ignored; only `.env.example` is tracked.
   Existing environment-variable support is preserved: the CLI also accepts
   `GEMINI_API_KEY`, and a real environment variable takes precedence over
   `.env`. The skill checks only whether a key is present — it never prints
   or exposes its value.

**Dependencies.** Requires Python 3.13 (verified) and `pip`. Install the
bundled dependency directly against the module's requirements file — no
separate environment-management system is required:

```powershell
python -m pip install -r "gemini-tts-module\requirements.txt"
```

```bash
python3 -m pip install -r "gemini-tts-module/requirements.txt"
```

(Adjust the path if you are not running from the skill folder. The skill
checks `import google.genai` before generating and installs from
`requirements.txt` if the import fails; if a virtual environment exists at
`gemini-tts-module/.venv`, the skill prefers that interpreter.)

## 7. Manual CLI usage

Without a skill host, run the bundled CLI directly (for example from the
skill folder):

```powershell
python "gemini-tts-module\tts.py" `
  --text "I can't believe what just happened!" `
  --speaker Kore `
  --style "cheerful and expressive" `
  --expression "<chuckle>" `
  --output-name "laugh.wav"
```

```bash
python3 "gemini-tts-module/tts.py" \
  --text "I can't believe what just happened!" \
  --speaker Kore \
  --style "cheerful and expressive" \
  --expression "<chuckle>" \
  --output-name "laugh.wav"
```

| Flag | Required | What it does |
|---|---|---|
| `--text` | Yes | The verbatim text to speak. |
| `--speaker` | Yes | Voice identifier (a documented prebuilt name such as `Kore` or `Puck`, or an Extended Voice Library / custom voice ID). See `gemini-tts-module/docs/speakers.md`. |
| `--style` | No | Short free-form delivery instruction, e.g. `cheerful and friendly`. See `gemini-tts-module/docs/styles.md`. |
| `--expression` | No | One or more inline `<...>` vocal tags, e.g. `<chuckle>`. See `gemini-tts-module/docs/expressions.md`. |
| `--output-name` | No | Bare `.wav` filename inside the output directory. Default `output.wav`. |
| `--output-dir` | No | Output directory for the WAV. Absolute paths used as given; relative paths resolve against the current working directory; created if missing. Default: `gemini-tts-module/audio output/`. |
| `--no-cache` | No | Bypass the generation cache entirely (no lookup, no store) and always make a fresh API call. By default an identical text + voice + style (+ model) re-run is copied from cache with no API call. |
| `--cache-dir` | No | Directory for cached WAVs (hashed by model + text + voice + style). Default: `gemini-tts-module/.tts-cache/`. |
| `--category` | No | Accepted for compatibility only; **not** a Gemini API parameter and never applied. |

Full reference: `gemini-tts-module/docs/arguments.md`. On success the CLI
prints a JSON object including the absolute `output_path`, `bytes`,
`warnings`, and `cache` (`"hit"` / `"miss"` / `"disabled"`, plus `cache_path`
when caching is on), and exits `0`. Run `tts.py --help` for the default
output location and cache flags at a glance.

## 8. Configuring the Audio Output Directory

By default, generated WAV files are saved in
`gemini-tts-module/audio output/` inside the skill folder. Through the skill,
the filename is chosen from the narration (the user's filename if given,
otherwise a short descriptive name such as `python-tutorial.wav`, falling
back to `voiceover.wav`); the standalone CLI's own default, when run without
`--output-name`, is `output.wav`. Use `--output-dir` to save anywhere else —
the directory is created automatically when necessary, and existing files are
never overwritten (the skill picks the next free `-2`, `-3`, … name instead).

**Example 1: Default output**

```powershell
python gemini-tts-module/tts.py --text "Hello world" --speaker Kore
# -> <skill-root>\gemini-tts-module\audio output\output.wav
```

**Example 2: Custom output directory** (absolute path)

```powershell
python gemini-tts-module/tts.py --text "Hello world" --speaker Kore --output-dir "D:\Voiceovers"
# -> D:\Voiceovers\output.wav
```

**Example 3: Custom directory and filename**

```powershell
python gemini-tts-module/tts.py --text "Hello world" --speaker Kore --output-dir "D:\Voiceovers" --output-name "introduction.wav"
# -> D:\Voiceovers\introduction.wav
```

**Example 4: Relative output directory**

```powershell
python gemini-tts-module/tts.py --text "Hello world" --speaker Kore --output-dir ".\generated-audio"
# -> <current-working-directory>\generated-audio\output.wav
```

Path rules:

- **Absolute paths** are used exactly as given, and paths containing spaces
  work when quoted.
- **Relative paths** resolve against the current working directory of the
  command you run — unlike the default location, which is always the
  module's `audio output/` regardless of where you run commands from.
- **Missing directories** (including nested parents) are created
  automatically. If a directory is invalid or inaccessible, the CLI fails
  gracefully with an output error (exit code `6`).
- **`--output-name` still works** and keeps its safety rules: it must be a
  bare `.wav` filename (no path separators — put the directory part in
  `--output-dir`, never in `--output-name`; other extensions are rejected;
  no extension means `.wav` is appended). Path traversal through
  `--output-name` is rejected.
- **Never silently overwritten:** if the target file already exists, the
  CLI fails — choose a different `--output-name` (or directory).
- On success the CLI prints the exact absolute `output_path` as JSON.
- Generated WAVs are git-ignored (wherever they land inside the repo).

**Caching — re-running the same line costs no API call.** Every successful
generation is also stored under `gemini-tts-module/.tts-cache/`, keyed by a
hash of the model + the exact text (including any `<...>` expression tags) +
speaker + style. Asking for the identical generation again — even with a
different `--output-name` or `--output-dir` — copies that cached WAV to the
new path (`"cache": "hit"` in the JSON) instead of calling Gemini again, and
works without an API key. Changing any of text, voice, style, expression, or
model is a miss (`"cache": "miss"`) and calls the API as before; the output
filename/directory never affect the key. `--output-name` collisions still
fail (exit `3`, never overwrite) — pick the next free name, and the cache
makes that retry free. Use `--no-cache` to force a fresh API call (nothing
is read from or written to the cache), `--cache-dir <path>` to relocate the
cache, or delete `gemini-tts-module/.tts-cache/` to clear it. Cache writes
are best-effort: if storing fails, generation still succeeds with a warning.

**Requesting a custom destination through the skill:** just say where you
want the file, for example when invoking `/gemini-tts-agent-skill`:

```text
/gemini-tts-agent-skill Narrate this intro script with the Kore voice and save it to D:\Voiceovers as intro.wav.
```

The skill passes your requested location directly via `--output-dir` (no
generate-then-copy step), verifies the file exists and is non-empty, and
reports the final absolute path. If you do not specify a destination, the
default `gemini-tts-module/audio output/` is used. If you do not specify a
filename, the skill derives a descriptive one from the narration (falling
back to `voiceover.wav`) and passes it via `--output-name`.

## 9. Updating

Update the clone in place with `git pull`, replacing the path with your
actual installation location:

```powershell
git -C "$env:USERPROFILE\.config\opencode\skills\gemini-tts-agent-skill" pull
```

```bash
git -C ~/.config/opencode/skills/gemini-tts-agent-skill pull
```

Your `gemini-tts-module/.env` is git-ignored, so updating does not overwrite
your API key. After updating, restart your agent or reload its skills so it
picks up changes (some agents, e.g. Codex, detect skill changes
automatically; others need a restart).

## 10. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Skill not discovered by your agent | Whole repository not cloned into a supported skills directory, folder renamed, or agent not restarted/reloaded. | Confirm `<skills-dir>/gemini-tts-agent-skill/SKILL.md` exists with the folder and `name:` both `gemini-tts-agent-skill`, then restart/reload the agent and re-check your agent's official skills docs. |
| Gemini CLI does not list the skill | Workspace folder not trusted, or list is stale. | Trust the folder (`/trust`), then run `/skills list` / `/skills reload`. |
| Hermes does not load project skills | Repository not trusted. | Run `hermes skills trust` inside the project once. |
| Copilot keeps asking for permission | The skill runs a Python script and does not pre-approve shell tools. | Approve the tool use for this skill if you trust it, or run the CLI manually (§7). |
| "Bundled TTS module incomplete" | `tts.py`/`requirements.txt` missing from `gemini-tts-module/`. | Re-clone or update the whole repository; the skill intentionally does not fall back to another installation. |
| `ModuleNotFoundError: google` | Dependency not installed in the interpreter. | Run `python -m pip install -r "gemini-tts-module\requirements.txt"` (§6). |
| Exit code `4`, "No API key found" | No key in `gemini-tts-module/.env` or environment. | Add `GOOGLE_API_KEY=...` to `gemini-tts-module/.env` (§6). Never paste the key into chat. |
| Exit code `3`, "Output file already exists" | Target filename is taken. | Choose a different `--output-name`. |
| Exit code `2` | Argument parsing error. | Check required flags; see `gemini-tts-module/docs/arguments.md`. |
| Exit code `5` | Gemini API call failed or returned no audio. | Surface the CLI's error message; check the speaker is a documented voice (`gemini-tts-module/docs/speakers.md`). |
| Exit code `6` | Output file could not be written. | Check the output directory (`--output-dir`, or the default `gemini-tts-module/audio output/`) exists or is creatable and writable. |
| Second run of the same line returns instantly / `"cache": "hit"` | Expected: identical text + voice + style (+ model) was copied from `gemini-tts-module/.tts-cache/` instead of a new API call. | Normal — no API cost was spent. Force a fresh take with `--no-cache`, or delete `.tts-cache/` to clear all cached audio. |
| Wrong skill loads | Another skill named `gemini-tts-agent-skill` earlier in search order. | Remove or rename the conflicting skill. |

To uninstall, delete the cloned `gemini-tts-agent-skill` folder. Your `.env`
lives inside its `gemini-tts-module/`, so deleting the clone removes your key
file as well.
