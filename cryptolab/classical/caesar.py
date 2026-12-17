def parse_key(key) -> int:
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
    return ch


def encrypt(plaintext: str, key) -> str:
    k = parse_key(key)
    return "".join(_shift_char(ch, k) for ch in plaintext)


def decrypt(ciphertext: str, key) -> str:
    k = parse_key(key)
    return "".join(_shift_char(ch, -k) for ch in ciphertext)


def brute_force(ciphertext: str) -> list[tuple[int, str]]:
    return [(k, decrypt(ciphertext, k)) for k in range(26)]
