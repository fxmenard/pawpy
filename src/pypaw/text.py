"""Text helpers."""

from __future__ import annotations

# characters that UTF-8 text shows when it was read as Latin-1 / Windows-1252
_MOJIBAKE_MARKERS = ("Ã", "Â", "â€")


def fix_mojibake(text: str, max_rounds: int = 3) -> str:
    """Repair UTF-8 text that was decoded as Latin-1, e.g. ``'FranÃ§ois'`` -> ``'François'``.

    Only text that shows the tell-tale markers is touched, and only if it decodes cleanly,
    so correct text (including legitimate accents) comes back unchanged. Text garbled
    several times over is repaired round by round.
    """
    for _ in range(max_rounds):
        if not any(marker in text for marker in _MOJIBAKE_MARKERS):
            break
        try:
            repaired = text.encode("cp1252").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            try:
                repaired = text.encode("latin-1").decode("utf-8")
            except (UnicodeEncodeError, UnicodeDecodeError):
                break
        if repaired == text:
            break
        text = repaired
    return text
