from Crypto.Cipher import DES
from Crypto.Random import get_random_bytes
from Crypto.Util.Padding import pad, unpad

KEY_SIZE = 8
BLOCK_SIZE = 8


def generate_key() -> bytes:
    return get_random_bytes(KEY_SIZE)


def encrypt(plaintext: bytes, key: bytes) -> tuple[bytes, bytes]:
    if len(key) != KEY_SIZE:
        raise ValueError("DES key must be 8 bytes (16 hex digits).")
    iv = get_random_bytes(BLOCK_SIZE)
    cipher = DES.new(key, DES.MODE_CBC, iv=iv)
    return iv, cipher.encrypt(pad(plaintext, BLOCK_SIZE))


def decrypt(iv: bytes, ciphertext: bytes, key: bytes) -> bytes:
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
    return DES.new(key, DES.MODE_ECB).encrypt(block)
