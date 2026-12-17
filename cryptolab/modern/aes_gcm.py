import hashlib

from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

KEY_SIZES = {128: 16, 192: 24, 256: 32}
ROUNDS = {128: 10, 192: 12, 256: 14}
NONCE_SIZE = 12
TAG_SIZE = 16


class NonceGuard:
    def __init__(self):
        self._seen: set[bytes] = set()

    def register(self, key: bytes, nonce: bytes) -> None:
        fp = hashlib.sha256(key + nonce).digest()
        if fp in self._seen:
            raise ValueError("Refused: this nonce was already used with this key (nonce reuse).")
        self._seen.add(fp)


_guard = NonceGuard()


def generate_key(bits: int = 256) -> bytes:
    if bits not in KEY_SIZES:
        raise ValueError("AES key size must be 128, 192 or 256 bits.")
    return get_random_bytes(KEY_SIZES[bits])


def check_key(key: bytes) -> None:
    if len(key) not in KEY_SIZES.values():
        raise ValueError("AES key must be 16, 24 or 32 bytes (128/192/256 bits).")


def encrypt(plaintext: bytes, key: bytes, aad: bytes = b"", nonce: bytes | None = None):
    check_key(key)
    if nonce is None:
        nonce = get_random_bytes(NONCE_SIZE)
    _guard.register(key, nonce)
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce, mac_len=TAG_SIZE)
    if aad:
        cipher.update(aad)
    ciphertext, tag = cipher.encrypt_and_digest(plaintext)
    return nonce, ciphertext, tag


def decrypt(key: bytes, nonce: bytes, ciphertext: bytes, tag: bytes, aad: bytes = b"") -> bytes:
    check_key(key)
    if len(tag) != TAG_SIZE:
        raise ValueError("Tag must be 16 bytes.")
    cipher = AES.new(key, AES.MODE_GCM, nonce=nonce, mac_len=TAG_SIZE)
    if aad:
        cipher.update(aad)
    try:
        return cipher.decrypt_and_verify(ciphertext, tag)
    except ValueError:
        raise ValueError("Authentication failed (MAC check failed): wrong key, or the "
                         "ciphertext / tag / AAD was modified.") from None
