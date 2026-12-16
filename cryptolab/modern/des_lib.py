"""DES message encryption with an established library (pycryptodome).

Mode: CBC with a fresh random 8-byte IV and PKCS#7 padding.
  * DES works on 64-bit (8-byte) blocks, so the message is padded with
    PKCS#7: if n bytes are missing, n bytes of value n are added (1..8).
  * The IV is random for every encryption so equal messages give different
    ciphertexts. The IV is not secret; it is sent with the ciphertext.

DES is shown for education only: its 56-bit key can be brute-forced.
"""

from Crypto.Cipher import DES
from Crypto.Random import get_random_bytes
from Crypto.Util.Padding import pad, unpad

KEY_SIZE = 8      # 64 bits, of which 56 are effective (8 are parity bits)
BLOCK_SIZE = 8


def generate_key() -> bytes:
    return get_random_bytes(KEY_SIZE)


def encrypt(plaintext: bytes, key: bytes) -> tuple[bytes, bytes]:
    """Return (iv, ciphertext)."""
    if len(key) != KEY_SIZE:
        raise ValueError("DES key must be 8 bytes (16 hex digits).")
    iv = get_random_bytes(BLOCK_SIZE)
    cipher = DES.new(key, DES.MODE_CBC, iv=iv)
    return iv, cipher.encrypt(pad(plaintext, BLOCK_SIZE))


def decrypt(iv: bytes, ciphertext: bytes, key: bytes) -> bytes:
    """Raise ValueError when the key is wrong (padding check fails) or data is malformed.

    Note: with a wrong key the padding check usually fails, but DES-CBC has no
    integrity check, so garbage can occasionally pass. AES-GCM fixes this.
    """
    if len(key) != KEY_SIZE:
        raise ValueError("DES key must be 8 bytes (16 hex digits).")
    if len(iv) != BLOCK_SIZE:
        raise ValueError("IV must be 8 bytes.")
    if not ciphertext or len(ciphertext) % BLOCK_SIZE:
        raise ValueError("Ciphertext length must be a multiple of 8 bytes.")
    cipher = DES.new(key, DES.MODE_CBC, iv=iv)
    try:
        return unpad(cipher.decrypt(ciphertext), BLOCK_SIZE)
    except ValueError:
        raise ValueError("Decryption failed: padding is incorrect (wrong key or corrupted data).") from None


def encrypt_block_ecb(block: bytes, key: bytes) -> bytes:
    """Single raw block with the library, used to cross-check des_course.py."""
    return DES.new(key, DES.MODE_ECB).encrypt(block)
