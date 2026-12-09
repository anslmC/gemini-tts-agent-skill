# Styles

`--style` maps to `speech_metadata.style` in the request part.

> Source: <https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/text-to-speech/prompting-guide>
> Request syntax: <https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/text-to-speech/overview#control-speech-style-with-metadata-and-tags>

## What the field does

`style` is a **free-form, turn-level delivery instruction** applied to the whole
turn: emotion, prosody, pacing, volume, and delivery style. Google does **not**
publish a closed enum of style values. Treat the examples below as illustrations,
not as a fixed list.

The Gemini 3.8 TTS models treat the transcript as verbatim text. Put sustained
delivery direction in `style`; put momentary sounds in inline tags (see
`expressions.md`).

## Documented examples (illustrative, not exhaustive)

| Example style value | Intent |
|---|---|
| `cheerful and friendly` | Warm, upbeat delivery |
| `whispered urgently` | Hushed but tense |
| `out of breath` | Breathless delivery |
| `warm and enthusiastic` | Engaging narration |
| `angry tone` | Angry delivery |
| `speaking rapidly` | Faster pace |
| `speaking slowly` | Slower pace |
| `sarcastic` | Sarcastic delivery |
| `high pitch, cheerful and excited inflection` | Prosody/pitch control |
| `monotone and flat` | Flat affect |
| `muttering, then reassuring` | Delivery shift across a turn |
| `casual, friendly` | Relaxed conversational tone |

## Guidance from Google

- **Most requests need no style at all.** Try an empty style first.
- **Keep it short.** Add a concise style string only for turns that need a
  specific adjustment, and reuse the same short string for consistency.
- **Do not put immutable traits in `style`.** Avoid age, gender, names, or
  permanent accent changes. Choose a matching voice from the Extended Voice
  Library or create one with voice design instead.
- **Do not add meta-instructions** such as "do not switch speaker identity" or
  "maintain identical timbre"; extra prompt text increases voice drift.
- **Design personas upfront** with voice design rather than long style blocks.
- If emotion changes mid-dialogue, split the script into separate turns, each
  with its own style (this module generates one turn per call).

## How this module passes it

When `--style` is provided, it is attached as
`types.SpeechMetadata(style=...)`. When omitted or blank, no style metadata is
sent. No value validation is performed beyond trimming, because Google does not
publish an allowed set.
