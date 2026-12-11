---
name: gemini-tts-agent-skill
description: Generate expressive voice narration using the bundled Gemini TTS module. Use when the user requests text-to-speech, voiceovers, narration, or audio generation.
---

# Gemini TTS Agent Skill

Turn text into a WAV voice-over with the Gemini 3.8 Flash TTS model. This
repository root is the Agent Skill folder: this `SKILL.md` is the instruction
layer and the Python module is bundled beside it in `gemini-tts-module/`.
The skill drives the bundled `tts.py` CLI; it never reimplements synthesis.
There is no separate installer and no separately installed module.

This skill supports explicit invocation with `/gemini-tts-agent-skill` and,
where the agent harness supports it, automatic triggering when a request
matches text-to-speech, voiceover, narration, or audio generation.

Everything below is resolved at runtime relative to this `SKILL.md`. Do not
assume a drive letter, operating system, username, current working
directory, or installation directory.

## Step 0 — Resolve `MODULE_ROOT` from this skill's own location

`SKILL_DIR` is the directory containing this `SKILL.md` (the repository root
as loaded by the harness). `MODULE_ROOT` is always the bundled module
directory inside it:

```text
{SKILL_DIR}/gemini-tts-module/
```

Resolve it only this way. Do not search unrelated directories for another
installation, do not look for a module-path pointer file, do not require an
environment variable to locate the module, and do not assume the current
working directory is the repository root.

**Validate before proceeding.** `{MODULE_ROOT}` must contain `tts.py` and
`requirements.txt`. If either is missing, do **not** continue and do not fall
back to some other copy you find elsewhere: report exactly which file is
missing from `{MODULE_ROOT}` and that the skill installation appears
incomplete (the whole repository should be re-cloned into the skills
directory). The directory is also expected to contain `.env.example`,
`docs/`, and `audio output/`.

Illustrative resolution (adapt to the user's shell; set `SKILL_DIR` to the
absolute directory containing this `SKILL.md` as the harness loaded it):

PowerShell:

```powershell
$SKILL_DIR = '<directory containing SKILL.md>'
$MODULE_ROOT = Join-Path $SKILL_DIR 'gemini-tts-module'
if (-not ((Test-Path -LiteralPath (Join-Path $MODULE_ROOT 'tts.py')) -and
          (Test-Path -LiteralPath (Join-Path $MODULE_ROOT 'requirements.txt')))) {
  throw "Bundled TTS module incomplete: expected tts.py and requirements.txt in $MODULE_ROOT"
}
```

bash / zsh:

```bash
SKILL_DIR='<directory containing SKILL.md>'
MODULE_ROOT="$SKILL_DIR/gemini-tts-module"
if [ ! -f "$MODULE_ROOT/tts.py" ] || [ ! -f "$MODULE_ROOT/requirements.txt" ]; then
  echo "Bundled TTS module incomplete: expected tts.py and requirements.txt in $MODULE_ROOT" >&2
  exit 1
fi
```

### Derived paths

Once `MODULE_ROOT` is validated, derive every path from it:

| Resource | Path |
|---|---|
| CLI | `{MODULE_ROOT}/tts.py` |
| API configuration | `{MODULE_ROOT}/.env` |
| Example configuration | `{MODULE_ROOT}/.env.example` |
| Dependencies | `{MODULE_ROOT}/requirements.txt` |
| Documentation | `{MODULE_ROOT}/docs/` |
| Default output directory | `{MODULE_ROOT}/audio output/` (filename selected per "Choosing the output filename" below) |
| Generation cache | `{MODULE_ROOT}/.tts-cache/` (git-ignored; keyed by model + text incl. expression tags + speaker + style — see Step 4) |

### Resolve the Python interpreter

Use an appropriate Python interpreter for the bundled module:

1. If `{MODULE_ROOT}/.venv/Scripts/python.exe` exists (Windows), use it.
2. Else if `{MODULE_ROOT}/.venv/bin/python` exists (macOS/Linux), use it.
3. Else fall back to `python` (or `python3`).

Call this resolved interpreter `PYTHON` and use it for every command below.

## Step 1 — Check prerequisites and configuration

Before generating anything, confirm:

1. `PYTHON` is runnable (`"$PYTHON" --version`).
2. The dependency is available in that interpreter:
   `"$PYTHON" -c "import google.genai"`. If the import fails, install the
   bundled dependency directly against the module's requirements file with
   `"$PYTHON" -m pip install -r "{MODULE_ROOT}/requirements.txt"`, then
   re-check the import. Do not set up any separate environment-management
   system beyond this.
3. A Gemini API key is configured.

The CLI reads `GOOGLE_API_KEY` (or `GEMINI_API_KEY`) from the process
environment and automatically loads the `.env` file next to `tts.py`, i.e.
`{MODULE_ROOT}/.env`.

If no key is configured, guide the user to set it up — do **not** try to run
generation yet:

- The expected configuration file is `{MODULE_ROOT}/.env` with exactly one
  line in this form:

  ```env
  GOOGLE_API_KEY=your_api_key_here
  ```

- If `{MODULE_ROOT}/.env` does not exist, create it by copying
  `{MODULE_ROOT}/.env.example` to `.env` (for example `Copy-Item` in
  PowerShell or `cp` in a POSIX shell), then have the user edit that local
  file themselves. **Never overwrite an existing `.env` file.**
- Get a key from https://aistudio.google.com/apikey.

You may read the local `.env` file to check whether a key line is present, but
**never ask the user to paste an API key into chat**, and never print, echo, or
log the key. If you must confirm configuration, report only whether a key is
present, not its value.

## Step 2 — Collect only the missing information

Gather what is required, and skip questions whose answers the user already gave.

| Field | Required | Notes |
|---|---|---|
| Text to speak | Yes | Verbatim transcript. Ask for it only if absent. |
| Speaker / voice | Yes | See `{MODULE_ROOT}/docs/speakers.md`. If the user has no preference, propose a documented prebuilt voice (for example `Kore`) and say you are using it. |
| Style | No | Optional sustained delivery instruction, e.g. `cheerful and friendly`. See `{MODULE_ROOT}/docs/styles.md`. |
| Expression | No | Optional inline tags in angle brackets, e.g. `<chuckle>`. See `{MODULE_ROOT}/docs/expressions.md`. |
| Output filename | No | If the user specified one, use it. Otherwise derive a descriptive filename from the narration request/transcript (see "Choosing the output filename" below) — never a fixed test filename, and do not ask the user to choose one unless they explicitly want control over it. |
| Destination (`--output-dir`) | No | Output directory. Omit to use the default `{MODULE_ROOT}/audio output`. If the user specified a location, pass it through as-is (absolute, or relative to the current working directory); do not ask again. Ask before generating only if not specified and a custom location may be wanted. |

Do not offer or accept options the CLI does not support. In particular,
`--category` is accepted by the CLI for compatibility but is **not** a Gemini
API parameter and is never applied — do not present it as a working feature.

### Choosing the output filename

Always pass `--output-name "<name>.wav"` explicitly when generating through
this skill. Do not rely on the CLI's own default filename (`output.wav` when
run standalone) and never use a fixed test filename as the normal default.
Select the name with this priority:

1. **User-provided filename wins.** Use it as given (subject only to the
   sanitization and collision rules below). If the user gave a path, split it:
   the directory part goes to `--output-dir` and only the bare basename goes
   to `--output-name`. If it has no extension, `.wav` is appended; replace any
   other extension with `.wav`.
2. **Otherwise derive a descriptive name** from the narration's subject,
   purpose, or content — usually two to five words taken from the user's
   request and/or the transcript. Illustrative examples only (not a fixed
   mapping):

   | User request | Derived filename |
   |---|---|
   | "Create a voiceover introducing my new AI productivity tool." | `ai-productivity-tool-introduction.wav` |
   | "Read this Python tutorial aloud." | `python-tutorial.wav` |
   | "Make a welcome message for new users." | `welcome-message.wav` |
   | "Narrate a YouTube video about AI." | `ai-video-narration.wav` |

3. **Fallback:** if the narration has no obvious subject or purpose, use
   `voiceover.wav`. Do not ask the user to choose a filename unless they
   explicitly want control over it.

**Sanitize the chosen stem** (whether derived or user-provided) before use —
this needs no filename-generation dependency, just these rules:

- Lowercase it; replace every run of characters outside `a-z0-9` with a single
  hyphen. This removes/replaces invalid filesystem characters such as
  `< > : " / \ | ? *`, spaces, underscores, and punctuation, and prevents any
  directory traversal or path separators (the result is always a bare
  filename — a directory part belongs in `--output-dir`, never in
  `--output-name`).
- Collapse repeated hyphens and trim leading/trailing hyphens, spaces, and
  periods.
- Keep it concise: truncate the stem to at most 50 characters, cutting at a
  hyphen/word boundary where possible, then trim any trailing hyphen again.
- If nothing usable remains after sanitization, use the fallback stem
  `voiceover`.
- Append exactly one `.wav` extension (strip a trailing `.wav` first, then
  add it back).

Example: a derived title like `AI: What's New in 2026?!` becomes
`ai-what-s-new-in-2026.wav`.

**Avoid collisions — never overwrite.** Before generating, check whether
`<output-dir>/<filename>` already exists (the default
`{MODULE_ROOT}/audio output`, or the directory from `--output-dir` when the
user gave one). If it does, append `-2`, `-3`, … before `.wav`
(e.g. `ai-productivity-tool-introduction-2.wav`) until you find a free name.
The CLI also refuses to overwrite (exit code `3`), so if it reports the file
already exists, increment the suffix and retry. Do not change the requested
output directory to dodge a collision, and always report the final absolute
path so any `-N` rename is visible to the user. Collision retries under a
`-N` name are free when the line was generated before: the CLI cache is
keyed by text + voice + style (+ model), not by filename, so the retry
copies the cached WAV without another API call (see Step 4).

## Step 3 — Consult the bundled documentation

Before choosing or confirming values, read the relevant file so you never
invent unsupported options:

- `{MODULE_ROOT}/docs/speakers.md` — the 30 documented prebuilt voices, plus
  Extended Voice Library and custom voice IDs.
- `{MODULE_ROOT}/docs/styles.md` — free-form style strings (no fixed enum; use
  short, illustrative values).
- `{MODULE_ROOT}/docs/expressions.md` — allowed inline `<...>` expression tags
  and their rules.
- `{MODULE_ROOT}/docs/arguments.md` — full CLI reference, API surface, JSON
  output, and exit codes.

## Step 4 — Generate with the existing CLI

Invoke the CLI; do not reimplement its logic. The default output directory
does not depend on the working directory (the script resolves it from its
own location); a relative `--output-dir`, if given, resolves against the
current working directory of the CLI invocation.

PowerShell:

```powershell
& "$PYTHON" "{MODULE_ROOT}/tts.py" `
  --text "Text to speak" `
  --speaker Kore `
  --style "cheerful and friendly" `
  --expression "<chuckle>" `
  --output-name "descriptive-name.wav"
```

bash / zsh:

```bash
"$PYTHON" "${MODULE_ROOT}/tts.py" \
  --text "Text to speak" \
  --speaker Kore \
  --style "cheerful and friendly" \
  --expression "<chuckle>" \
  --output-name "descriptive-name.wav"
```

Notes:

- `--text` and `--speaker` are required.
- `--style` and `--expression` are optional; omit them when not needed.
- `--expression` accepts only one or more `<...>` tags, not natural language.
- `--output-name` must be a **bare `.wav` filename** (no path separators). The
  file is written inside the output directory: `{MODULE_ROOT}/audio output`
  by default, or the directory given with `--output-dir`. If the name has no
  extension, `.wav` is appended; other extensions are rejected. Through this
  skill, always pass the name selected per "Choosing the output filename"
  (user-provided, derived, sanitized, collision-checked), combined with
  `--output-dir "<path>"` when the user requested a custom destination.
- `--output-dir` is optional. Omit it for the default
  `{MODULE_ROOT}/audio output`. When the user specified a destination, pass
  it directly as `--output-dir "<path>"` (for example `--output-dir "D:\Voiceovers"`);
  absolute paths are used as given, relative paths resolve against the
  current working directory, and the directory is created if it does not
  exist. Generate directly into the requested directory — do not generate
  into the default directory and copy afterwards.
- `--category` is accepted but not applied (reported with a warning); avoid
  using it.
- **Generation cache (default on).** The CLI caches each WAV at
  `{MODULE_ROOT}/.tts-cache/<hash>.wav`, keyed by model + exact text
  (including composed `<...>` expression tags) + speaker + style — *not* by
  filename or output directory. Re-running the identical line therefore
  copies the cached audio with no API call (and no API key needed), even to
  a new `--output-name`/`--output-dir`. Leave caching on unless the user
  explicitly wants a fresh take: then pass `--no-cache` (bypasses lookup
  and storage). `--cache-dir "<path>"` relocates the cache. Never delete or
  hand-edit `{MODULE_ROOT}/.tts-cache/` unless the user asks to clear it.

On success the CLI prints a JSON object to stdout that includes an absolute
`output_path`, `bytes`, `warnings`, and `cache` (`"hit"` when the WAV was
copied from cache, `"miss"` when the API was called and the result stored,
`"disabled"` under `--no-cache`), and exits `0`. Read `output_path` from
that JSON rather than assuming the location, and when reporting a hit you
may note that no API call was spent.

## Step 5 — Verify and handle the output location

Verify the generated file exists and is non-empty (size greater than zero
bytes), then report its final **absolute** path to the user.

**Default output:** `{MODULE_ROOT}/audio output/<selected-filename>.wav`,
where `<selected-filename>` is chosen per "Choosing the output filename"
above (user-provided, otherwise derived from the narration, falling back to
`voiceover.wav`). Do not ask the user to choose a filename unless they
explicitly want control over it, and do not ask unnecessary questions when
the user has already provided a filename or destination.

Pass any requested destination directly to the CLI — do not generate into
the default directory and copy afterwards:

1. If the user specified an output directory, add
   `--output-dir "<requested path>"` (absolute, or relative to the current
   working directory) together with the selected
   `--output-name "<filename>.wav"`. The CLI creates the directory if it does
   not exist, and `--output-name` must still be a bare `.wav` filename (no
   path separators — the directory part belongs in `--output-dir`, never in
   `--output-name`).
2. If the user did not specify a destination, omit `--output-dir` so the
   default `{MODULE_ROOT}/audio output` is used, still passing the selected
   `--output-name`.
3. Never overwrite an existing file: before generating, check for a collision
   in the target directory and, if the selected name is taken, append `-2`,
   `-3`, … until free (the CLI also refuses to overwrite; if it reports the
   output file already exists, increment the suffix and retry — do not replace
   the existing file and do not change the output directory).
4. Verify the final file (`output_path` from the CLI JSON) exists and is
   non-empty (size greater than zero bytes).
5. Always report the final **absolute** output path to the user.

## Error handling

The CLI exits non-zero and prints a JSON error object (`status`, `error_type`,
`message`) on failure:

| Exit code | Meaning | What to do |
|---|---|---|
| `0` | Success | Report the absolute output path. |
| `2` | Argument parsing error | Fix missing/invalid flags. |
| `3` | Validation error | Common causes: empty `--text`, malformed `--expression`, non-`.wav` or path-like `--output-name`, or the output file already exists. For a collision, increment the `-2`, `-3`, … suffix (the CLI's automatic renaming is disabled, so the skill selects the next free name) and retry; never overwrite. |
| `4` | Configuration error | Missing API key or client init failure — revisit Step 1. |
| `5` | Generation error | The API call failed or returned no audio. Surface the message. |
| `6` | Output error | The file could not be written (for example, an inaccessible `--output-dir`). Check the output directory is writable. |

## Ground rules

- Resolve `MODULE_ROOT` as `{SKILL_DIR}/gemini-tts-module` from this skill's
  own location first; never hardcode a personal path, never search for or
  require a separately installed module, and never assume the current working
  directory.
- Always call `{MODULE_ROOT}/tts.py` with the resolved `PYTHON`; never write a
  new synthesis script.
- Never invent speakers, styles, or tags that are not in `{MODULE_ROOT}/docs/`.
- Never ask the user to paste an API key into chat, and never paste, print, or
  log API keys. Never overwrite an existing `{MODULE_ROOT}/.env`.
- Do not silently overwrite files; verify the output exists and is non-empty.
- Leave the generation cache on by default: an identical re-run (same text,
  voice, style, expression, model) is a cache hit with no API call, even
  under a `-2` collision filename. Use `--no-cache` only when the user
  explicitly wants a fresh take.
- Always pass an explicit, sanitized `--output-name`: the user's filename if
  given, otherwise a short descriptive name derived from the narration
  (lowercase, hyphen-separated, at most 50 characters, `.wav` extension),
  falling back to `voiceover.wav` — never a fixed test filename. If the name
  is taken in the target directory, append `-2`, `-3`, … instead of
  overwriting.
- Report the final absolute path.
