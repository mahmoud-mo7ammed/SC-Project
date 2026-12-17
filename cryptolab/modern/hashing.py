import hashlib
import hmac
import secrets


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def bit_difference(hex_a: str, hex_b: str) -> int:
    return bin(int(hex_a, 16) ^ int(hex_b, 16)).count("1")


def change_one_character(text: str) -> str:
    if not text:
        return "a"
    last = text[-1]
    if last.isalpha():
        new = last.lower() if last.isupper() else last.upper()
    else:
        new = chr(ord(last) + 1)
    return text[:-1] + new


def generate_hmac_key() -> bytes:
    return secrets.token_bytes(32)


def hmac_sha256(key: bytes, message: bytes) -> str:
    if not key:
        raise ValueError("HMAC key must not be empty.")
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def hmac_verify(key: bytes, message: bytes, tag_hex: str) -> bool:
    expected = hmac_sha256(key, message)
    return hmac.compare_digest(expected, "".join(tag_hex.split()).lower())
