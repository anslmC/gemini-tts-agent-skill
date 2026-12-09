# Speakers and Voices

`--speaker` maps to the Gemini API field `speechConfig.voiceConfig.voice`.

> Source: <https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/text-to-speech/overview#voice-options>
> Voices API listing: <https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/text-to-speech/overview#voice-library>

## Three kinds of voice identifiers

The `voice` field accepts:

1. **Prebuilt voice names** — 30 curated voices (listed below).
2. **Extended Voice Library IDs** — more than 2,000 curated voices across
   languages, accents, and personas. Pass the voice ID in the same field.
3. **Custom voice IDs** — `voice_...` IDs from voice design/remixing/replication,
   or stateless `voicekey_...` keys. Custom voices are a Preview feature and
   user-owned custom voices are available only in the `global` location.

This module does **not** create voices; it only selects one by identifier.

## Prebuilt voices (verified)

These 30 names are the documented prebuilt voices for the Gemini 3.8 TTS
models. The name is the API identifier. AI Studio may display a voice with a
friendly label, but the `voice` field uses these identifiers.

| Voice | Characteristic | Voice | Characteristic |
|---|---|---|---|
| Achernar | Soft | Achird | Friendly |
| Algenib | Gravelly | Algieba | Smooth |
| Alnilam | Firm | Aoede | Breezy |
| Autonoe | Bright | Callirrhoe | Easy-going |
| Charon | Informative | Despina | Smooth |
| Enceladus | Breathy | Erinome | Clear |
| Fenrir | Excitable | Gacrux | Mature |
| Iapetus | Clear | Kore | Firm |
| Laomedeia | Upbeat | Leda | Youthful |
| Orus | Firm | Puck | Upbeat |
| Pulcherrima | Forward | Rasalgethi | Informative |
| Sadachbia | Lively | Sadaltager | Knowledgeable |
| Schedar | Even | Sulafat | Warm |
| Umbriel | Easy-going | Vindemiatrix | Gentle |
| Zephyr | Bright | Zubenelgenubi | Casual |

The CLI normalizes these names case-insensitively to their canonical spelling.

## Extended Voice Library

The Extended Voice Library contains 2,000+ preset voices. To use one, pass its
ID as `--speaker`. The full catalog is not hardcoded here because it changes and
must be queried from Google.

Documented way to enumerate voices (requires a live API call):

```python
from google import genai

client = genai.Client(enterprise=True, project="PROJECT_ID", location="global")
response = client.voices.list(type_=["prebuilt"], search="narrator", page_size=50)
for voice in response.voices or []:
    print(voice.id, voice.language_code, voice.gender, voice.description)
```

Each returned voice includes metadata such as `id`, `language_code`, `accent`,
`gender`, `pitch`, `persona`, and `description`. The `list` method supports the
`type` filter (`prebuilt`, `prompted`, `replicated`) and `search`; it does not
support filtering by other metadata such as `language_code` or `gender`.

## Categories

**There is no voice "category" parameter in the Gemini API.** Category-like
groupings seen in AI Studio are a UI concept. The `--category` flag is accepted
but not applied and is never sent to the API. Do not treat category names as
voice identifiers.

## Unverified identifiers

The following identifiers are **not** in the documented prebuilt list and their
existence is **unverified** without a live `voices.list` call:

- `Brio` (used in the original proof-of-concept script)
- `Bodi` (used in the CLI example)
- `Fola` (used in the audit brief)

They may be Extended Voice Library or custom voices. This module passes unknown
identifiers through and reports `"voice_is_known_prebuilt": false`; a generation
request using a non-existent voice will fail at the API.
