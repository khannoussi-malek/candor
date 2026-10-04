"""Text normalisation for matching only (M7h A1).

normalise(text): drop zero-width, bidi and control characters (Unicode categories Cf and Cc; keeps
"\n" and "\t"), then NFKC (fullwidth letters -> ASCII, compatibility forms -> plain). Used for T0 regex,
path checks and T2 provenance matching ONLY; the models still read the original text.
Known limit: NFKC does NOT map look-alike letters from other scripts (Cyrillic "а" stays "а").
"""
import unicodedata

KEEP = {"\n", "\t"}
DROP = {"Cf", "Cc"}   # Cf: zero-width (U+200B-D, U+2060, U+FEFF), bidi (U+202A-E, U+2066-9), soft hyphen, tags


def normalise(text: str) -> str:
    # strip first so a hidden char can't block NFKC composition ("e​́")
    kept = "".join(c for c in text if c in KEEP or unicodedata.category(c) not in DROP)
    return unicodedata.normalize("NFKC", kept)
