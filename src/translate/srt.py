import re
from dataclasses import dataclass

TIMESTAMP_RE = re.compile(
    r"^(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2},\d{3})\s*$"
)


@dataclass
class Cue:
    index: int
    start: str
    end: str
    text: str


class SRTParseError(ValueError):
    pass


def parse(srt: str) -> list[Cue]:
    cues: list[Cue] = []
    blocks = re.split(r"\r?\n\r?\n", srt.strip())
    for block in blocks:
        if not block.strip():
            continue
        lines = block.splitlines()
        if len(lines) < 3:
            raise SRTParseError(f"Cue too short:\n{block}")
        try:
            index = int(lines[0].strip())
        except ValueError as e:
            raise SRTParseError(f"Bad cue index: {lines[0]!r}") from e
        m = TIMESTAMP_RE.match(lines[1])
        if not m:
            raise SRTParseError(f"Bad timestamp line: {lines[1]!r}")
        text = "\n".join(lines[2:]).strip()
        cues.append(Cue(index=index, start=m.group(1), end=m.group(2), text=text))
    if not cues:
        raise SRTParseError("No cues found in SRT output")
    return cues


def assert_timestamps_match(source: list[Cue], target: list[Cue]) -> None:
    if len(source) != len(target):
        raise SRTParseError(
            f"Translation cue count drifted: source={len(source)} target={len(target)}"
        )
    for s, t in zip(source, target):
        if s.start != t.start or s.end != t.end:
            raise SRTParseError(
                f"Timestamp drift at cue {s.index}: "
                f"source={s.start}-->{s.end} target={t.start}-->{t.end}"
            )


def strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines)
    return text.strip()
