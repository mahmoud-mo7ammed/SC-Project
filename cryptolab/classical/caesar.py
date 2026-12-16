"""Caesar cipher (manual implementation).

Each letter is shifted by a fixed amount k:
    C = (P + k) mod 26        P = (C - k) mod 26

Text handling: upper/lower case is kept, and characters that are not English
letters (spaces, digits, punctuation) are copied unchanged. No padding is needed.
"""


def parse_key(key) -> int:
    """Accept an int or a string like "3" or "-5"; return the shift in 0..25."""
    try:
        k = int(str(key).strip())
    except ValueError:
        raise ValueError("Caesar key must be a whole number, for example 3.") from None
    return k % 26


def _shift_char(ch: str, shift: int) -> str:
    if "A" <= ch <= "Z":
        return chr((ord(ch) - ord("A") + shift) % 26 + ord("A"))
    if "a" <= ch <= "z":
        return chr((ord(ch) - ord("a") + shift) % 26 + ord("a"))
    return ch  # not a letter: leave it as it is


def encrypt(plaintext: str, key) -> str:
    k = parse_key(key)
    return "".join(_shift_char(ch, k) for ch in plaintext)


def decrypt(ciphertext: str, key) -> str:
    k = parse_key(key)
    return "".join(_shift_char(ch, -k) for ch in ciphertext)


def brute_force(ciphertext: str) -> list[tuple[int, str]]:
    """Weakness demo: there are only 26 keys, so try them all."""
    return [(k, decrypt(ciphertext, k)) for k in range(26)]
