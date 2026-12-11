"""Reusable command-line module for Gemini text-to-speech.

This module wraps the Gemini 3.8 Flash TTS model using the GenerateContent API
(``client.models.generate_content``), which is the surface documented by Google
for this model. The Interactions API is explicitly listed as *not supported*
for ``gemini-3.8-flash-tts``.

Design notes:
- Importing this module must not perform network calls or write files.
- ``synthesize`` is the callable entry point; ``main`` is the CLI wrapper.
- ``--category`` is accepted for CLI compatibility but is NOT a Gemini API
  parameter. It is reported as not applied and never sent to the model.
- ``--expression`` is appended to the transcript as inline angle-bracket tags.
- Successful generations are cached by (model, transcript incl. expression
  tags, speaker, style) under ``.tts-cache/`` beside this file, so re-running
  the same line with the same voice copies the cached WAV instead of spending
  another API call. ``--no-cache`` disables lookup and storage; ``--cache-dir``
  overrides the cache location.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

from google import genai
from google.genai import types

DEFAULT_MODEL = "gemini-3.8-flash-tts"
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent / "audio output"
DEFAULT_OUTPUT_NAME = "output.wav"
DEFAULT_CACHE_DIR = Path(__file__).resolve().parent / ".tts-cache"

# The 30 prebuilt voice names documented by Google for the Gemini 3.8 TTS
# models. The API also accepts Extended Voice Library IDs and custom voice IDs
# (voice_..., voicekey_...), so this set is used for normalization and
# informational reporting, never as a hard allow-list.
PREBUILT_VOICES = frozenset(
    {
        "Achernar",
        "Achird",
        "Algenib",
        "Algieba",
        "Alnilam",
        "Aoede",
        "Autonoe",
        "Callirrhoe",
        "Charon",
        "Despina",
        "Enceladus",
        "Erinome",
        "Fenrir",
        "Gacrux",
        "Iapetus",
        "Kore",
        "Laomedeia",
        "Leda",
        "Orus",
        "Puck",
        "Pulcherrima",
        "Rasalgethi",
        "Sadachbia",
        "Sadaltager",
        "Schedar",
        "Sulafat",
        "Umbriel",
        "Vindemiatrix",
        "Zephyr",
        "Zubenelgenubi",
    }
)

_EXPRESSION_RE = re.compile(r"^(?:\s*<[^<>]+>\s*)+$")


class TTSValidationError(Exception):
    """Invalid user-supplied arguments."""


class TTSConfigurationError(Exception):
    """Missing or invalid local configuration (for example, API key)."""


class TTSGenerationError(Exception):
    """The Gemini API call failed or returned no usable audio."""


class TTSOutputError(Exception):
    """The audio file could not be written."""


def _load_env(path: Path = Path(__file__).with_name(".env")) -> None:
    """Load simple KEY=VALUE pairs from a local .env file, if present.

    Existing environment variables win (``setdefault``).
    """
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _normalize_speaker(speaker: str) -> str:
    """Validate a speaker/voice identifier and normalize known prebuilt names."""
    value = speaker.strip()
    if not value:
        raise TTSValidationError("--speaker must not be empty.")
    lowered = value.lower()
    for name in PREBUILT_VOICES:
        if name.lower() == lowered:
            return name
    return value


def _normalize_style(style: str | None) -> str | None:
    """Validate an optional free-form style instruction."""
    if style is None:
        return None
    value = style.strip()
    return value or None


def _normalize_expression(expression: str | None) -> str | None:
    """Validate optional inline expression tags.

    Only angle-bracket tags are accepted, for example ``<chuckle>`` or
    ``<sigh> <short pause>``. Natural-language descriptions are rejected
    because they are not expression tags.
    """
    if expression is None:
        return None
    value = expression.strip()
    if not value:
        return None
    if not _EXPRESSION_RE.match(value):
        raise TTSValidationError(
            "--expression must be one or more inline tags in angle brackets, "
            "for example '<chuckle>' or '<sigh> <short pause>'. "
            "Natural-language descriptions are not expression tags."
        )
    return value


def _compose_text(text: str, expression: str | None) -> str:
    """Validate the transcript and append inline expression tags, if any."""
    value = text.strip()
    if not value:
        raise TTSValidationError("--text must not be empty.")
    if expression:
        value = f"{value} {expression}"
    return value


def _normalize_output_name(output_name: str) -> str:
    """Validate the requested filename and ensure a .wav extension."""
    value = output_name.strip()
    if not value:
        raise TTSValidationError("--output-name must not be empty.")
    if any(sep in value for sep in ("/", "\\")):
        raise TTSValidationError(
            "--output-name must be a bare filename, not a path. "
            "Audio is saved inside the chosen output directory (the module's "
            "'audio output' directory by default; see --output-dir)."
        )
    if value in (".", "..") or Path(value).is_absolute():
        raise TTSValidationError("--output-name is not a valid filename.")
    invalid = sorted({ch for ch in value if ch in '<>:"|?*' or ord(ch) < 32})
    if invalid:
        raise TTSValidationError(
            "--output-name contains characters that are not allowed in a "
            f"filename: {''.join(invalid)!r}."
        )
    if value.endswith((" ", ".")):
        raise TTSValidationError(
            "--output-name must not end with a space or period."
        )
    suffix = Path(value).suffix
    if suffix.lower() == ".wav":
        return value
    if suffix == "":
        return f"{value}.wav"
    raise TTSValidationError(
        f"--output-name must use the .wav extension (got '{suffix}'). "
        "Generated audio is WAV, so other extensions are not supported."
    )


def resolve_output_path(
    output_name: str = DEFAULT_OUTPUT_NAME,
    output_dir: str | os.PathLike[str] | None = None,
) -> Path:
    """Resolve the final audio path.

    The default directory is independent of the caller's CWD. A relative
    ``output_dir`` resolves against the caller's current working directory.
    """
    filename = _normalize_output_name(output_name)
    base = Path(output_dir).expanduser().resolve() if output_dir else DEFAULT_OUTPUT_DIR
    return base / filename


def _cache_key(transcript: str, speaker: str, style: str | None, model: str) -> str:
    """Hash the inputs that determine the audio: text, voice, style, model.

    ``category`` is excluded (never sent to the API) and the output filename /
    directory are excluded, so the same line re-rendered to a new filename is
    still a hit. Expression tags are already composed into ``transcript``.
    """
    canonical = json.dumps(
        {"model": model, "speaker": speaker, "style": style, "text": transcript},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _cache_path(
    transcript: str,
    speaker: str,
    style: str | None,
    model: str,
    cache_dir: str | os.PathLike[str] | None = None,
) -> Path:
    base = Path(cache_dir).expanduser().resolve() if cache_dir else DEFAULT_CACHE_DIR
    return base / f"{_cache_key(transcript, speaker, style, model)}.wav"


def _read_cache(cache_path: Path) -> bytes | None:
    """Return cached WAV bytes, or None on miss/corrupt entry/unreadable file."""
    try:
        if cache_path.is_file() and cache_path.stat().st_size > 0:
            return cache_path.read_bytes() or None
    except OSError:
        return None
    return None


def _store_cache(cache_path: Path, data: bytes) -> None:
    """Store WAV bytes atomically (best-effort; callers warn, never fail)."""
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache_path.with_name(f".{cache_path.name}.{os.getpid()}.tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, cache_path)
    finally:
        tmp.unlink(missing_ok=True)


def _get_client() -> "genai.Client":
    """Create a Gemini client using the existing API-key approach."""
    _load_env()
    if not (os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY")):
        raise TTSConfigurationError(
            "No API key found. Add GOOGLE_API_KEY to "
            f"{Path(__file__).with_name('.env')} (see .env.example)."
        )
    try:
        # TTS speech fields (speech_config / speech_metadata) are exposed on the
        # v1beta surface; the SDK's API-key default is v1, whose schema rejects
        # them. This matches the original proof-of-concept client configuration.
        return genai.Client(http_options={"api_version": "v1beta"})
    except Exception as exc:  # noqa: BLE001 - surface a clear configuration error
        raise TTSConfigurationError(
            f"Failed to initialize the Gemini client: {exc}"
        ) from exc


def _build_request(
    text: str,
    speaker: str,
    style: str | None,
) -> tuple[list[types.Content], types.GenerateContentConfig]:
    """Build the documented GenerateContent request for Gemini TTS."""
    part_kwargs: dict[str, Any] = {"text": text}
    if style:
        part_kwargs["speech_metadata"] = types.SpeechMetadata(style=style)
    contents = [
        types.Content(role="user", parts=[types.Part(**part_kwargs)]),
    ]
    config = types.GenerateContentConfig(
        response_modalities=["AUDIO"],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(voice=speaker),
        ),
    )
    return contents, config


def _extract_audio(response: Any) -> tuple[bytes, str | None]:
    """Extract decoded audio bytes and MIME type from a GenerateContent response."""
    candidates = getattr(response, "candidates", None) or []
    if not candidates or not getattr(candidates[0], "content", None):
        raise TTSGenerationError("Gemini returned no candidates/audio content.")
    parts = getattr(candidates[0].content, "parts", None) or []
    for part in parts:
        inline = getattr(part, "inline_data", None)
        if inline is not None and getattr(inline, "data", None):
            data = inline.data
            if isinstance(data, str):
                data = base64.b64decode(data)
            return data, getattr(inline, "mime_type", None)
    raise TTSGenerationError("Gemini returned no inline audio data.")


def synthesize(
    text: str,
    speaker: str,
    style: str | None = None,
    expression: str | None = None,
    category: str | None = None,
    output_name: str = DEFAULT_OUTPUT_NAME,
    model: str = DEFAULT_MODEL,
    client: "genai.Client" | None = None,
    output_dir: str | os.PathLike[str] | None = None,
    use_cache: bool = True,
    cache_dir: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """Generate speech and write a WAV file. Returns a metadata dictionary.

    ``category`` is accepted for interface compatibility but is not a Gemini
    API parameter; it is reported as not applied.

    With ``use_cache`` (default), an identical (model, text incl. expression
    tags, speaker, style) generation already in the cache is copied to the
    output path with no API call — and no API key needed. ``cache_dir``
    overrides the default ``.tts-cache/`` beside this file. The result's
    ``cache`` field is ``"hit"``, ``"miss"``, or ``"disabled"``.
    """
    speaker_value = _normalize_speaker(speaker)
    style_value = _normalize_style(style)
    expression_value = _normalize_expression(expression)
    transcript = _compose_text(text, expression_value)
    path = resolve_output_path(output_name, output_dir)

    warnings: list[str] = []
    category_value = category.strip() if category else None
    if category_value:
        warnings.append(
            f"Category '{category_value}' is not a Gemini API parameter and "
            "was not applied. Gemini exposes voices, style, and inline tags, "
            "but no category selector."
        )
    if speaker_value not in PREBUILT_VOICES:
        warnings.append(
            f"Speaker '{speaker_value}' is not one of the 30 documented "
            "prebuilt voices. It was passed through as a voice identifier; "
            "it may be an Extended Voice Library or custom voice ID."
        )

    if path.exists():
        raise TTSValidationError(
            f"Output file already exists: {path}. "
            "Choose a different --output-name (automatic renaming is disabled)."
        )

    def _result(data_len: int, mime: str | None, cache_status: str, cpath: Path | None):
        return {
            "status": "ok",
            "output_path": str(path),
            "filename": path.name,
            "bytes": data_len,
            "model": model,
            "speaker": speaker_value,
            "voice_is_known_prebuilt": speaker_value in PREBUILT_VOICES,
            "style": style_value,
            "expression": expression_value,
            "category": category_value,
            "category_applied": False,
            "mime_type": mime,
            "warnings": warnings,
            "cache": cache_status,
            "cache_path": str(cpath) if cpath else None,
        }

    cache_path = (
        _cache_path(transcript, speaker_value, style_value, model, cache_dir)
        if use_cache
        else None
    )
    if cache_path is not None:
        cached = _read_cache(cache_path)
        if cached is not None:
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(cached)
            except Exception as exc:  # noqa: BLE001
                raise TTSOutputError(
                    f"Failed to write audio file '{path}': {exc}"
                ) from exc
            return _result(len(cached), "audio/wav", "hit", cache_path)

    contents, config = _build_request(transcript, speaker_value, style_value)

    if client is None:
        client = _get_client()

    try:
        response = client.models.generate_content(
            model=model,
            contents=contents,
            config=config,
        )
    except Exception as exc:  # noqa: BLE001 - convert to a typed generation error
        raise TTSGenerationError(f"Gemini generation failed: {exc}") from exc

    data, mime_type = _extract_audio(response)

    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    except Exception as exc:  # noqa: BLE001 - convert to a typed output error
        raise TTSOutputError(f"Failed to write audio file '{path}': {exc}") from exc

    if cache_path is not None:
        try:
            _store_cache(cache_path, data)
        except OSError as exc:  # a failed cache write must not fail generation
            warnings.append(f"Could not store audio in the TTS cache: {exc}")

    return _result(
        len(data), mime_type, "miss" if cache_path is not None else "disabled", cache_path
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tts.py",
        description=(
            "Generate a WAV voice-over with Gemini 3.8 Flash TTS. "
            f"By default the WAV is saved to {DEFAULT_OUTPUT_DIR / DEFAULT_OUTPUT_NAME} "
            "(an absolute path beside this script, independent of your current "
            "working directory); use --output-dir/--output-name to choose "
            "another location. Identical text+voice+style generations are "
            "served from the local cache instead of a new API call."
        ),
        epilog=(
            "Examples:\n"
            f"  tts.py --text \"Hello\" --speaker Kore\n"
            f"    -> {DEFAULT_OUTPUT_DIR / DEFAULT_OUTPUT_NAME}\n"
            "  tts.py --text \"Hello\" --speaker Kore --output-dir D:\\Voiceovers --output-name intro.wav\n"
            "    -> D:\\Voiceovers\\intro.wav\n"
            "  Re-run the same line/voice: copied from cache, no API call "
            "(--no-cache to force a fresh call)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--text", required=True, help="Text to synthesize (verbatim transcript).")
    parser.add_argument("--speaker", required=True, help="Gemini voice identifier, e.g. Kore or Puck.")
    parser.add_argument(
        "--category",
        default=None,
        help=(
            "Accepted for compatibility but NOT a Gemini API parameter. "
            "It is reported as not applied."
        ),
    )
    parser.add_argument(
        "--style",
        default=None,
        help="Optional free-form speaking style, e.g. 'cheerful and friendly'.",
    )
    parser.add_argument(
        "--expression",
        default=None,
        help="Optional inline expression tags in angle brackets, e.g. '<chuckle>'.",
    )
    parser.add_argument(
        "--output-name",
        default=DEFAULT_OUTPUT_NAME,
        help="WAV filename inside the output directory (default: output.wav).",
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help=(
            "Directory for the generated WAV. Absolute paths are used as "
            "given; relative paths resolve against the current working "
            "directory. Created if it does not exist. Default: the "
            "module's 'audio output' directory."
        ),
    )
    parser.add_argument(
        "--no-cache",
        action="store_true",
        help=(
            "Do not read or write the local generation cache; always make a "
            "fresh API call. By default, re-running the identical text, "
            "speaker, style, expression, and model copies the cached WAV "
            "instead of spending another API call."
        ),
    )
    parser.add_argument(
        "--cache-dir",
        default=None,
        help=(
            "Directory for cached WAVs, keyed by a hash of model + text + "
            f"speaker + style. Default: {DEFAULT_CACHE_DIR}."
        ),
    )
    return parser


def _emit_error(error_type: str, message: str, exit_code: int) -> int:
    payload = {"status": "error", "error_type": error_type, "message": message}
    print(json.dumps(payload, ensure_ascii=False))
    print(f"error: {message}", file=sys.stderr)
    return exit_code


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns a process exit code."""
    args = _build_parser().parse_args(argv)
    try:
        result = synthesize(
            text=args.text,
            speaker=args.speaker,
            style=args.style,
            expression=args.expression,
            category=args.category,
            output_name=args.output_name,
            output_dir=args.output_dir,
            use_cache=not args.no_cache,
            cache_dir=args.cache_dir,
        )
    except TTSValidationError as exc:
        return _emit_error("validation_error", str(exc), 3)
    except TTSConfigurationError as exc:
        return _emit_error("configuration_error", str(exc), 4)
    except TTSGenerationError as exc:
        return _emit_error("generation_error", str(exc), 5)
    except TTSOutputError as exc:
        return _emit_error("output_error", str(exc), 6)
    except Exception as exc:  # noqa: BLE001 - last-resort machine-readable error
        return _emit_error("unexpected_error", str(exc), 1)

    for warning in result.get("warnings", []):
        print(f"warning: {warning}", file=sys.stderr)
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
