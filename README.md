# video-translate

CLI that takes a video, transcribes the audio with timestamps using Google Gemini, and writes two `.srt` subtitle files — one in the source language and one in your target language.

## Setup

1. Install ffmpeg:
   ```
   brew install ffmpeg
   ```
2. Install the CLI:
   ```
   pip install -e .
   ```
   (Or with [uv](https://github.com/astral-sh/uv): `uv pip install -e .`)
3. Get a Gemini API key from https://aistudio.google.com/apikey, then:
   ```
   cp .env.example .env
   ```
   and paste your key into `.env`.

## Usage

```
translate path/to/video.mp4 --to spanish
```

Options:

| Flag | Description |
| --- | --- |
| `--to / -t` | Target language, free-form (e.g. `spanish`, `"Brazilian Portuguese"`, `ja`). Required. |
| `--out-dir / -o` | Output directory (default: same dir as input video). |
| `--model` | Gemini model (default: `gemini-2.5-flash`). |
| `--keep-audio` | Keep the extracted audio file for debugging. |

Outputs two files:

```
<videoname>.<sourcelang>.srt   # transcription in detected source language
<videoname>.<targetlang>.srt   # translation in your target language
```

## Example

```
$ translate interview.mp4 --to japanese
[1/4] Extracting audio with ffmpeg...
[2/4] Uploading audio to Gemini...
[3/4] Transcribing (source: english)...
[4/4] Translating to japanese...
Wrote interview.english.srt
Wrote interview.japanese.srt
```

## Notes

- Gemini File API supports files up to ~2GB and retains them for 48 hours.
- Audio is downsampled to mono 16kHz 64kbps mp3 before upload — small and fast.
- For very long videos (>2 hrs) you may want to chunk; not currently supported.
