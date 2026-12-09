# Expressions (Inline Vocal Tags)

`--expression` maps to **inline tags placed inside the transcript text**, written
in angle brackets (`<...>`).

> Source: <https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/text-to-speech/prompting-guide#vocal-bursts-and-non-speech-sounds>
> Request syntax: <https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/text-to-speech/overview#control-speech-style-with-metadata-and-tags>

## What counts as an expression tag

Expressions are **point-in-time non-speech human vocalizations and pauses** placed
inline where they should occur, for example:

```text
Wait... <short pause> did you hear that? <gasp> Someone's at the door.
```

They are distinct from `--style` (sustained, turn-level delivery). Do **not**
pass natural-language descriptions (for example "laugh a little") as expression
tags; the CLI rejects them.

## Recommended tags (verified)

Google documents the following recommended inline tags:

| Tag | Tag | Tag | Tag |
|---|---|---|---|
| `<argh>` | `<breath>` | `<heavy breath>` | `<exhales>` |
| `<cackle>` | `<cheer>` | `<chuckle>` / `<chuckles>` | `<cough>` |
| `<cry>` | `<gasp>` | `<giggle>` | `<groan>` |
| `<growl>` | `<grunt>` | `<grr>` | `<hiss>` |
| `<laugh>` / `<laughter>` | `<moan>` | `<pant>` | `<pff>` / `<phew>` |
| `<scream>` | `<shout>` | `<shriek>` | `<sigh>` / `<sighs>` |
| `<sneeze>` | `<snicker>` | `<snort>` | `<sob>` |
| `<throat-clearing>` | `<tsk>` | `<whimper>` | `<whispers>` / `<whispering>` |
| `<yawn>` | `<short pause>` | `<long pause>` | |

## Placement and usage

- Place the tag exactly where the sound should occur in the transcript.
- Use angle brackets for the highest audio quality.
- Prefer **human vocalizations** over non-vocal sound effects (for example,
  avoid applause-style sounds).
- **Keep tags in English even when the transcript is in another language**, for
  best results.
- Pauses can also be shaped with punctuation, dashes (`--`), and ellipses
  (`...`), in addition to `<short pause>` / `<long pause>`.

## How this module passes it

`--expression` is validated to contain only angle-bracket tags, then **appended
to the end of `--text`** with a single space. For example:

```powershell
--text "I can't believe what just happened!" --expression "<chuckle>"
```

produces the transcript:

```text
I can't believe what just happened! <chuckle>
```

To place a tag mid-sentence, put it directly in `--text` instead (for example,
`--text "Wait... <short pause> did you hear that?"`). This is supported because
the model reads inline tags from the transcript itself.

## Validation

Accepted: one or more `<...>` tags, optionally separated by whitespace, e.g.
`<chuckle>` or `<sigh> <short pause>`.

Rejected: natural-language text, unbracketed words, or malformed tags. The CLI
exits with a validation error rather than silently treating prose as a tag.
