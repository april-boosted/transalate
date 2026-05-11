import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Optional

import typer
from dotenv import load_dotenv

from . import audio, gemini, srt

app = typer.Typer(
    add_completion=False,
    help="Transcribe a video and output source + translated SRT subtitles.",
)


def _slug(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", name.strip().lower()).strip("-")
    return s or "lang"


def _err(msg: str) -> None:
    typer.secho(f"error: {msg}", fg=typer.colors.RED, err=True)


@app.command()
def main(
    video: Path = typer.Argument(..., exists=True, readable=True, help="Input video file."),
    to: str = typer.Option(..., "--to", "-t", help='Target language, e.g. "spanish" or "ja".'),
    out_dir: Optional[Path] = typer.Option(
        None, "--out-dir", "-o", help="Output directory (default: input video's directory)."
    ),
    model: str = typer.Option("gemini-2.5-flash", "--model", help="Gemini model."),
    keep_audio: bool = typer.Option(False, "--keep-audio", help="Keep the extracted audio file."),
) -> None:
    load_dotenv()
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        _err("GEMINI_API_KEY is not set. Add it to .env or export it.")
        raise typer.Exit(code=1)

    try:
        audio.ensure_ffmpeg()
    except audio.FFmpegError as e:
        _err(str(e))
        raise typer.Exit(code=1)

    out_dir = out_dir or video.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    base = video.stem

    if keep_audio:
        audio_path = out_dir / f"{base}.audio.mp3"
        cleanup_audio = False
    else:
        tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False)
        tmp.close()
        audio_path = Path(tmp.name)
        cleanup_audio = True

    try:
        typer.echo("[1/4] Extracting audio with ffmpeg...")
        audio.extract_audio(video, audio_path)

        typer.echo("[2/4] Uploading audio to Gemini...")
        client = gemini.make_client(api_key)

        typer.echo("[3/4] Transcribing...")
        source_lang, source_srt_text = gemini.transcribe_to_srt(client, audio_path, model)
        typer.echo(f"      detected source language: {source_lang}")

        source_cues = srt.parse(source_srt_text)

        source_out = out_dir / f"{base}.{_slug(source_lang)}.srt"
        source_out.write_text(source_srt_text.rstrip() + "\n", encoding="utf-8")

        typer.echo(f"[4/4] Translating to {to}...")
        target_srt_text = gemini.translate_srt(client, source_srt_text, to, model)
        target_cues = srt.parse(target_srt_text)
        srt.assert_timestamps_match(source_cues, target_cues)

        target_out = out_dir / f"{base}.{_slug(to)}.srt"
        target_out.write_text(target_srt_text.rstrip() + "\n", encoding="utf-8")

        typer.echo(f"Wrote {source_out}")
        typer.echo(f"Wrote {target_out}")

    except audio.FFmpegError as e:
        _err(str(e))
        raise typer.Exit(code=1)
    except srt.SRTParseError as e:
        _err(f"Gemini returned malformed SRT: {e}")
        raise typer.Exit(code=2)
    except Exception as e:
        _err(f"{type(e).__name__}: {e}")
        raise typer.Exit(code=1)
    finally:
        if cleanup_audio and audio_path.exists():
            try:
                audio_path.unlink()
            except OSError:
                pass


if __name__ == "__main__":
    app()
