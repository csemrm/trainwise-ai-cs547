"""Detect and parse multiple-choice questions ("... A. Foo B. Bar C. Baz") so the pipeline can search for each
option and ask for the single best-supported letter. Single-answer questions only."""
import re

_OPTION = re.compile(r"(?:^|(?<=\s))\(?([A-F])[.)]\s+(?=\S)")
_MULTI_SELECT = re.compile(r"\b(select|choose|pick)\s+(two|three|four|2|3|4)\b", re.IGNORECASE)
_TRAILER = re.compile(r"\s*(correct answer|answer|explanation)\s*:.*$", re.IGNORECASE | re.DOTALL)
MAX_OPTION_CHARS = 200
MIN_STEM_CHARS = 15


def parse_choices(text: str) -> tuple[str, dict[str, str]] | None:
    """Return (question stem, {letter: option text}) or None when the text is not a single-answer
    multiple-choice question. Options must run A, B, C... in order (at least two)."""
    if _MULTI_SELECT.search(text):
        return None  # "select TWO": not supported, answered as a normal question instead
    found = list(_OPTION.finditer(text))
    # options come at the end of the question, so prefer the LAST "A." that starts a valid chain
    # (an earlier "plan A." inside the stem must not swallow the real options)
    for start_index in reversed(range(len(found))):
        first = found[start_index]
        if first.group(1) != "A":
            continue
        chain = [first]
        for m in found[start_index + 1:]:
            if m.group(1) == chr(ord(chain[-1].group(1)) + 1):
                chain.append(m)
        if len(chain) < 2:
            continue
        stem = text[: first.start()].strip()
        if len(stem) < MIN_STEM_CHARS:
            continue
        options: dict[str, str] = {}
        for i, m in enumerate(chain):
            end = chain[i + 1].start() if i + 1 < len(chain) else len(text)
            body = " ".join(text[m.end():end].split())
            if i + 1 == len(chain):
                body = _TRAILER.sub("", body)  # drop "Correct Answer: ..." style trailers after the last option
            if not body:
                return None
            options[m.group(1)] = body[:MAX_OPTION_CHARS].strip()
        return " ".join(stem.split()), options
    return None
