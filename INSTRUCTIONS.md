# Instructions

## Prerequisites

Two one-time setup steps before you can run the tool:

1. **Install ffmpeg** (not currently on your system):
   ```
   brew install ffmpeg
   ```

2. **Get a Gemini API key** from https://aistudio.google.com/apikey, then:
   ```
   cd /Users/aprilli/translate
   cp .env.example .env
   ```
   Open `.env` and paste your key after `GEMINI_API_KEY=`.

## Run

```
cd /Users/aprilli/translate
.venv/bin/translate path/to/video.mp4 --to spanish
```

Outputs two files next to the input video:
- `video.<sourcelang>.srt` — transcription in the detected source language
- `video.spanish.srt` — translation in your target language

Translation timestamps are verified against the source line-for-line, so playback stays in sync.

## Options

| Flag | Description |
| --- | --- |
| `--to / -t` | Target language, free-form (e.g. `spanish`, `"Brazilian Portuguese"`, `ja`). **Required.** |
| `--out-dir / -o` | Output directory (default: same dir as input video). |
| `--model` | Gemini model (default: `gemini-2.5-flash`). |
| `--keep-audio` | Keep the extracted audio file for debugging. |

## Examples

```
.venv/bin/translate interview.mp4 --to japanese
.venv/bin/translate lecture.mov --to "Brazilian Portuguese" -o ~/subs
.venv/bin/translate clip.mkv -t french --keep-audio
```

## Troubleshooting

- **`ffmpeg is not installed`** → run `brew install ffmpeg`.
- **`GEMINI_API_KEY is not set`** → check that `.env` exists and the key is filled in.
- **`Gemini returned malformed SRT`** → re-run; if persistent, try `--model gemini-2.5-pro`.
- **Need to upgrade dependencies** →
  ```
  cd /Users/aprilli/translate
  .venv/bin/pip install -e . --upgrade
  ```
