import secrets

from .common import ALPHABET, letters_only


def validate_key(key: str) -> str:
    k = "".join(key.split()).upper()
    if len(k) != 26 or set(k) != set(ALPHABET):
        missing = "".join(sorted(set(ALPHABET) - set(k)))
        extra = f" Missing letters: {missing}." if missing else ""
        raise ValueError("Key must contain every letter A-Z exactly once (26 letters)." + extra)
    return k


def key_from_keyword(keyword: str) -> str:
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
