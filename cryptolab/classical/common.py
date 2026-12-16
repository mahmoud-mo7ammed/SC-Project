"""Helpers shared by the classical ciphers."""

import string

ALPHABET = string.ascii_uppercase  # "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# Approximate letter frequencies of English text (percent), used to show
# why substitution ciphers fall to frequency analysis.
ENGLISH_FREQ = {
    "E": 12.7, "T": 9.1, "A": 8.2, "O": 7.5, "I": 7.0, "N": 6.7, "S": 6.3,
    "H": 6.1, "R": 6.0, "D": 4.3, "L": 4.0, "C": 2.8, "U": 2.8, "M": 2.4,
    "W": 2.4, "F": 2.2, "G": 2.0, "Y": 2.0, "P": 1.9, "B": 1.5, "V": 1.0,
    "K": 0.8, "J": 0.15, "X": 0.15, "Q": 0.1, "Z": 0.07,
}


def letters_only(text: str) -> str:
    """Normalise text: upper-case it and keep only the letters A-Z.

    Spaces, digits, punctuation and accented letters are removed.
    """
    return "".join(ch for ch in text.upper() if ch in ALPHABET)


def letter_frequencies(text: str) -> list[tuple[str, int, float]]:
    """Count letters in `text`; return [(letter, count, percent)] sorted by count."""
    letters = letters_only(text)
    total = len(letters)
    counts = {ch: 0 for ch in ALPHABET}
    for ch in letters:
        counts[ch] += 1
    rows = [(ch, n, (100.0 * n / total) if total else 0.0) for ch, n in counts.items()]
    rows.sort(key=lambda r: (-r[1], r[0]))
    return rows
