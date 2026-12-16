"""Monoalphabetic substitution cipher (manual implementation).

The key is a permutation of the alphabet: the i-th key letter replaces the
i-th alphabet letter.

    Alphabet: ABCDEFGHIJKLMNOPQRSTUVWXYZ
    Key:      QWERTYUIOPASDFGHJKLZXCVBNM   ->  A->Q, B->W, C->E, ...

Text handling: case is kept, non-letters are copied unchanged, no padding.
"""

import secrets

from .common import ALPHABET, letters_only


def validate_key(key: str) -> str:
    """Return the key in upper case, or raise ValueError if it is not a permutation of A-Z."""
    k = "".join(key.split()).upper()
    if len(k) != 26 or set(k) != set(ALPHABET):
        missing = "".join(sorted(set(ALPHABET) - set(k)))
        extra = f" Missing letters: {missing}." if missing else ""
        raise ValueError("Key must contain every letter A-Z exactly once (26 letters)." + extra)
    return k


def key_from_keyword(keyword: str) -> str:
    """Build a key from a keyword: keyword letters first (no repeats), then the rest of A-Z."""
    seen: list[str] = []
    for ch in letters_only(keyword) + ALPHABET:
        if ch not in seen:
            seen.append(ch)
    return "".join(seen)


def random_key() -> str:
    letters = list(ALPHABET)
    secrets.SystemRandom().shuffle(letters)
    return "".join(letters)


def _substitute(text: str, source: str, target: str) -> str:
    table = {}
    for a, b in zip(source, target):
        table[a] = b
        table[a.lower()] = b.lower()
    return "".join(table.get(ch, ch) for ch in text)


def encrypt(plaintext: str, key: str) -> str:
    return _substitute(plaintext, ALPHABET, validate_key(key))


def decrypt(ciphertext: str, key: str) -> str:
    return _substitute(ciphertext, validate_key(key), ALPHABET)
