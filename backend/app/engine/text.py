"""Text cleaning.

Scammers hide words from filters by swapping letters ("Kүc" with a Cyrillic у) or
inserting invisible characters. We undo those tricks, and keep a map back to the
original positions so the website can highlight the exact words the person pasted.
"""
import re
import unicodedata
from dataclasses import dataclass

INVISIBLE = {"\u200b", "\u2060", "\ufeff", "\u200e", "\u200f", "\u00ad", "\u202a", "\u202c", "\u202d", "\u202e"}
JOINERS = {"\u200c", "\u200d"}  # meaningful in Hindi and other Indian scripts, a trick inside Latin words

HOMOGLYPHS = str.maketrans({
    "а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x", "і": "i", "ѕ": "s", "ј": "j",
    "к": "k", "м": "m", "т": "t", "в": "b", "н": "h", "ү": "y", "ԁ": "d", "ո": "n", "ɡ": "g", "ı": "i",
    "α": "a", "ο": "o", "ρ": "p", "ν": "v", "τ": "t", "ι": "i", "κ": "k", "υ": "u", "ε": "e",
    "’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-",
})


@dataclass
class CleanText:
    original: str
    text: str
    index: list[int]          # index[i] = position in the original of text[i]
    disguised: list[tuple[int, int]]  # original spans where letters were disguised

    def span(self, start: int, end: int) -> tuple[int, int]:
        if start >= end:
            return (0, 0)
        return self.index[start], self.index[end - 1] + 1


def clean(original: str) -> CleanText:
    out: list[str] = []
    index: list[int] = []
    disguised: list[tuple[int, int]] = []
    for word in re.finditer(r"\S+|\s+", original):
        token = word.group()
        has_latin = any("a" <= c.lower() <= "z" for c in token)
        tricked = False
        for offset, char in enumerate(token):
            pos = word.start() + offset
            if char in INVISIBLE or (char in JOINERS and has_latin):
                tricked = tricked or has_latin
                continue
            folded = unicodedata.normalize("NFKC", char).lower()
            swapped = folded.translate(HOMOGLYPHS)
            if has_latin and folded != swapped and folded.isalpha():
                tricked = True
            # Only swap look-alike letters inside words that also contain Latin letters,
            # so a genuine Russian or Greek message is left alone.
            for c in (swapped if has_latin or not folded.isalpha() else folded):
                out.append(c)
                index.append(pos)
        if tricked:
            disguised.append((word.start(), word.end()))
    return CleanText(original, "".join(out), index, disguised)
