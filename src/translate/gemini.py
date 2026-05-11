import time
from pathlib import Path

from google import genai
from google.genai import types

from .srt import strip_code_fences

TRANSCRIBE_PROMPT = """Transcribe this audio into SRT subtitle format.

Requirements:
- Detect the spoken language and transcribe in THAT language. Do NOT translate.
- Use accurate timestamps in `HH:MM:SS,mmm` format.
- One cue per natural utterance (a few seconds each).
- Standard SRT structure: index, timestamp line, text line(s), blank line between cues.

Output format — exactly this, nothing else:
  Line 1: `# LANG: <language name in English>`
  Line 2: blank
  Line 3+: SRT cues starting with index `1`.

Output ONLY the above. No markdown fences. No commentary."""


def _build_translate_prompt(target_language: str) -> str:
    return f"""Translate the following SRT subtitles to {target_language}.

Rules:
- Preserve EVERY cue index exactly.
- Preserve EVERY timestamp exactly (do not change a single digit).
- Translate ONLY the text lines.
- Keep blank lines between cues.
- Do not merge, split, add, or remove cues.

Output ONLY the translated SRT — no fences, no commentary, no preamble."""


def make_client(api_key: str) -> genai.Client:
    return genai.Client(api_key=api_key)


def _wait_for_file(client: genai.Client, file_obj, timeout_s: float = 120.0):
    start = time.monotonic()
    while file_obj.state.name == "PROCESSING":
        if time.monotonic() - start > timeout_s:
            raise TimeoutError(
                f"Gemini file upload stuck in PROCESSING after {timeout_s}s"
            )
        time.sleep(1.5)
        file_obj = client.files.get(name=file_obj.name)
    if file_obj.state.name != "ACTIVE":
        raise RuntimeError(f"Uploaded file ended in state {file_obj.state.name}")
    return file_obj


def transcribe_to_srt(
    client: genai.Client,
    audio_path: Path,
    model: str,
) -> tuple[str, str]:
    """Returns (source_language, srt_text)."""
    uploaded = client.files.upload(file=str(audio_path))
    uploaded = _wait_for_file(client, uploaded)

    response = client.models.generate_content(
        model=model,
        contents=[uploaded, TRANSCRIBE_PROMPT],
        config=types.GenerateContentConfig(temperature=0),
    )
    raw = strip_code_fences(response.text or "")

    lang, srt_body = _split_lang_header(raw)
    return lang, srt_body


def _split_lang_header(text: str) -> tuple[str, str]:
    lines = text.splitlines()
    lang = "unknown"
    body_start = 0
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower().startswith("# lang:"):
            lang = stripped.split(":", 1)[1].strip() or "unknown"
            body_start = i + 1
        break
    body = "\n".join(lines[body_start:]).lstrip("\n")
    return lang, body


def translate_srt(
    client: genai.Client,
    source_srt: str,
    target_language: str,
    model: str,
) -> str:
    prompt = _build_translate_prompt(target_language)
    response = client.models.generate_content(
        model=model,
        contents=[prompt, source_srt],
        config=types.GenerateContentConfig(temperature=0),
    )
    return strip_code_fences(response.text or "")
