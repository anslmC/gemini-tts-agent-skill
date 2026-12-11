# CLI Arguments

`tts.py` is a reusable command-line wrapper around Gemini 3.8 Flash TTS
(`gemini-3.8-flash-tts`) using the **GenerateContent API**
(`client.models.generate_content`).

> Source: <https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/text-to-speech/overview>
> Model reference: <https://docs.cloud.google.com/gemini/platform/models/gemini/3-8-flash-tts>

## Usage

```powershell
# <MODULE_ROOT> is gemini-tts-module/, beside the root SKILL.md; it contains tts.py and requirements.txt
python "<MODULE_ROOT>/tts.py" `
  --text "I can't believe what just happened!" `
  --speaker Kore `
  --style "cheerful and expressive" `
  --expression "<chuckle>" `
  --output-name "laugh.wav"
```

## Arguments

| Argument | Required | Gemini API field | Purpose |
|---|---|---|---|
| `--text` | Yes | `parts[].text` | Verbatim transcript to synthesize. |
| `--speaker` | Yes | `speechConfig.voiceConfig.voice` | Voice identifier (prebuilt name, Extended Voice Library ID, or custom voice ID). |
| `--category` | No | **None** | Accepted for CLI compatibility only. Not a Gemini API parameter; never applied. |
| `--style` | No | `parts[].speechMetadata.style` | Free-form, turn-level delivery instruction. |
| `--expression` | No | Inline text (`<...>`) | One or more inline vocal tags appended to the transcript. |
| `--output-name` | No | **None** (our argument) | Bare `.wav` filename inside the output directory (default `output.wav`). |
| `--output-dir` | No | **None** (our argument) | Output directory for the WAV. Absolute paths used as given; relative paths resolve against the caller's current working directory; created if missing. Default: the module's `audio output` directory. |
| `--no-cache` | No | **None** (our argument) | Bypass the generation cache (no lookup, no store); always make a fresh API call. |
| `--cache-dir` | No | **None** (our argument) | Directory for cached WAVs. Default: the module's `.tts-cache` directory. |

## API surface and version

This module calls `client.models.generate_content(...)` with:

- `response_modalities=["AUDIO"]`
- `speech_config.voice_config.voice` for `--speaker`
- `parts[].speech_metadata.style` for `--style`
- inline `<...>` tags in `parts[].text` for `--expression`

The Gemini 3.8 Flash TTS model reference marks the **Interactions API as not
supported**, so this module does not use `client.interactions.create()`.

> Model reference: <https://docs.cloud.google.com/gemini/platform/models/gemini/3-8-flash-tts>

**Version note (verified by a live test):** with an API-key client, the
`google-genai` SDK defaults to API version `v1`, whose request schema rejects
`speechMetadata` and `speechConfig` with `400 INVALID_ARGUMENT`. The module
therefore pins `api_version="v1beta"` (the same version used by the original
proof of concept), where the TTS fields are accepted.

The official samples use a Gemini Enterprise client
(`genai.Client(enterprise=True, project=..., location=...)`). This module keeps
the existing API-key approach (`GOOGLE_API_KEY`) and was verified against the
Gemini Developer API. Behavior differences between the two platforms are
**unverified**.

### `--text`

The transcript is treated by the model as verbatim speech. Write natural spoken
text. Instructions such as "Say cheerfully:" may be read aloud; use `--style`
instead for delivery control.

### `--speaker`

Maps directly to `speech_config.voice_config.voice`. See `speakers.md` for the
30 documented prebuilt voices and how Extended Voice Library / custom voice IDs
work. Unknown identifiers are passed through unchanged (they are not rejected).

### `--category`

**Not a Gemini API parameter.** Google's GenerateContent API and Voices API do
not expose a "category" selector; category-like groupings (for example in AI
Studio) are a UI concern. The flag is accepted so callers can pass it, but it is
reported as `"category_applied": false` and a warning is emitted. It is never
sent to the model.

### `--style`

Maps to `speech_metadata.style`. Free-form string; Google does not enumerate
allowed values. See `styles.md`.

### `--expression`

Maps to inline angle-bracket tags in the transcript. The value is validated to
contain only `<...>` tags and is appended to `--text` (for example,
`"I can't believe it! <chuckle>"`). Natural-language descriptions are rejected.
See `expressions.md`.

### `--output-name`

Our own argument, not a Gemini field. Behavior:

- Audio is saved inside the output directory: `<MODULE_ROOT>/audio output/`
  by default (regardless of the caller's current working directory), or the
  directory given with `--output-dir`.
- The filename is used exactly as provided. If it has no extension, `.wav` is
  appended. A non-`.wav` extension is rejected.
- Path separators are rejected; only a bare filename is allowed. Put any
  directory part in `--output-dir`, never in `--output-name`.
- The output directory is created if missing.
- If the file already exists, the command fails with a clear error. Automatic
  renaming is disabled — existing files are never silently overwritten.

### `--output-dir`

Our own argument, not a Gemini field. Behavior:

- **Default:** when omitted, audio is saved in `<MODULE_ROOT>/audio output/`
  (absolute, independent of the caller's current working directory) — the
  pre-existing behavior, unchanged.
- **Absolute paths** are used exactly as given. Paths containing spaces work
  when quoted by the shell. A leading `~` is expanded to the user's home
  directory.
- **Relative paths** resolve against the caller's current working directory
  (for example `--output-dir ".\generated-audio"` saves under the directory
  the command is run from). The reported `output_path` is always absolute.
- **Missing directories are created**, including nested parents
  (`parents=True, exist_ok=True`).
- **Combine with `--output-name`** to choose both directory and filename,
  e.g. `--output-dir "D:\Voiceovers" --output-name "intro.wav"` saves
  `D:\Voiceovers\intro.wav`. `--output-name` validation is unchanged:
  bare `.wav` filename only, path traversal rejected.
- **Invalid or inaccessible directories** (for example a path whose parent
  is an existing file, or a directory you cannot write to) fail gracefully
  with an `output_error` (exit code `6`); no partial file is reported as
  success.
- If the target file already exists in the chosen directory, the command
  fails with a validation error (exit code `3`); automatic renaming is
  disabled.

### Caching (`--no-cache`, `--cache-dir`)

Our own argument, not a Gemini field. Behavior:

- **Key:** a SHA-256 hash of the canonical JSON of `{model, text, speaker,
  style}`, where `text` is the transcript *including* any composed
  `<...>` expression tags and `speaker`/`style` are the normalized values.
  `--category` is excluded (it is never sent to the API), as are
  `--output-name` and `--output-dir` — so the same line re-rendered to a
  different filename or directory is still a hit.
- **Hit:** if `<cache-dir>/<hash>.wav` exists and is non-empty, its bytes
  are copied to the output path and the command succeeds with
  `"cache": "hit"` — **no API call is made and no API key is required**.
  An empty/corrupt entry is treated as a miss and regenerated.
- **Miss:** the API is called as before, the WAV is written to the output
  path, and a copy is stored in the cache (`"cache": "miss"`). Cache
  writes are atomic (temp file + rename) and best-effort: if storing
  fails, generation still succeeds and a warning is added to `warnings`.
- **`--no-cache`** disables both lookup and storage and reports
  `"cache": "disabled"` with `"cache_path": null` — every run makes a
  fresh API call. Use it when the user explicitly wants a new take.
- **`--cache-dir`** overrides the cache location (absolute, or relative to
  the caller's current working directory; created if missing). Default:
  `<MODULE_ROOT>/.tts-cache/` (git-ignored). Delete that directory to
  clear the cache.
- The never-overwrite rule is unchanged and checked **first**: if the
  target file already exists the command fails (exit code `3`) before any
  cache lookup, so pick a new `--output-name` — the retry is then usually
  a free cache hit.

## Output

On success the command prints one JSON object to stdout and exits `0`:

```json
{
  "status": "ok",
  "output_path": "<MODULE_ROOT>/audio output/laugh.wav",
  "filename": "laugh.wav",
  "bytes": 172880,
  "model": "gemini-3.8-flash-tts",
  "speaker": "Kore",
  "voice_is_known_prebuilt": true,
  "style": "cheerful and expressive",
  "expression": "<chuckle>",
  "category": null,
  "category_applied": false,
  "mime_type": "audio/wav",
  "warnings": [],
  "cache": "miss",
  "cache_path": "<MODULE_ROOT>/.tts-cache/<hash>.wav"
}
```

`output_path` is absolute. `mime_type` comes from the API response (WAV by
default for unary `generateContent` requests); on a cache hit it is
`audio/wav`. `cache` is `"hit"` (copied from cache, no API call), `"miss"`
(API called and result stored), or `"disabled"` (`--no-cache`); `cache_path`
is the cache file path, or `null` when caching is disabled.

## Error behavior

On failure the command prints a JSON error object to stdout (and a short human
message to stderr) and exits non-zero:

```json
{"status": "error", "error_type": "validation_error", "message": "..."}
```

| Exit code | Meaning |
|---|---|
| `0` | Success |
| `1` | Unexpected internal error |
| `2` | Argument parsing error (missing/invalid flags) |
| `3` | Validation error (empty text, bad expression, bad output name, file exists) |
| `4` | Configuration error (missing API key / client init failure) |
| `5` | Generation error (API call failed or returned no audio) |
| `6` | Output error (could not write the file) |

## Requirements

- **Python:** 3.13 (verified in this environment; other Python 3.x versions are
  not verified).
- **Dependency:** `google-genai==3.8.0` (installed and verified).
- **Install:**

  ```powershell
  python -m pip install -r "<MODULE_ROOT>/requirements.txt"
  ```

## Configuration

The API key is read from `GOOGLE_API_KEY` (or `GEMINI_API_KEY`) in the process
environment. A local `.env` file next to `tts.py` is loaded automatically; see
`.env.example`. Keys are never printed in logs, errors, or JSON output.

## Related documentation

- `speakers.md` — voice identifiers and categories
- `styles.md` — style controls
- `expressions.md` — inline expression tags
