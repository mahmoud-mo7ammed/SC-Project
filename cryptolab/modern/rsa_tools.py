from math import gcd

from Crypto.Cipher import PKCS1_OAEP
from Crypto.Hash import SHA256
from Crypto.PublicKey import RSA


def is_prime(n: int) -> bool:
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    f = 3
    while f * f <= n:
        if n % f == 0:
            return False
        f += 2
    return True


def extended_gcd(a: int, b: int) -> tuple[int, int, int]:
    if b == 0:
        return a, 1, 0
    g, x1, y1 = extended_gcd(b, a % b)
    return g, y1, x1 - (a // b) * y1


def mod_inverse(e: int, phi: int) -> int:
    g, x, _ = extended_gcd(e, phi)
    if g != 1:
        raise ValueError(f"e = {e} has no inverse mod {phi} because gcd(e, phi) = {g}.")
    return x % phi


def square_and_multiply(base: int, exp: int, mod: int) -> tuple[int, list[str]]:
    result = 1
    steps = []
    for bit in bin(exp)[2:]:
        before = result
        result = (result * result) % mod
        line = f"bit {bit}: square {before}^2 mod {mod} = {result}"
        if bit == "1":
            prev = result
            result = (result * base) % mod
            line += f", multiply {prev}*{base} mod {mod} = {result}"
        steps.append(line)
    return result, steps


def toy_rsa(p: int, q: int, e: int, m: int) -> dict:
    for name, value in (("p", p), ("q", q)):
        if not is_prime(value):
            raise ValueError(f"{name} = {value} is not prime.")
    if p == q:
        raise ValueError("p and q must be different primes.")
    n = p * q
    phi = (p - 1) * (q - 1)
    if not 1 < e < phi:
        raise ValueError(f"e must satisfy 1 < e < phi = {phi}.")
    if gcd(e, phi) != 1:
        raise ValueError(f"gcd(e, phi) = gcd({e}, {phi}) = {gcd(e, phi)}; it must be 1. Choose another e.")
    if not 0 <= m < n:
        raise ValueError(f"The message number m must satisfy 0 <= m < n = {n}.")
    d = mod_inverse(e, phi)
    c, enc_steps = square_and_multiply(m, e, n)
    m2, dec_steps = square_and_multiply(c, d, n)
    return {"p": p, "q": q, "n": n, "phi": phi, "e": e, "d": d, "m": m, "c": c,
            "m_recovered": m2, "check": (e * d) % phi,
            "enc_steps": enc_steps, "dec_steps": dec_steps}


HASH = SHA256
HASH_LEN = 32


def generate_keypair(bits: int = 2048):
    if bits < 2048:
        raise ValueError("Use at least 2048-bit RSA keys.")
    return RSA.generate(bits)


def max_message_len(key) -> int:
    return key.size_in_bytes() - 2 * HASH_LEN - 2


def oaep_encrypt(public_key, data: bytes) -> bytes:
    limit = max_message_len(public_key)
    if len(data) > limit:
        raise ValueError(f"Message too long for RSA-OAEP: {len(data)} bytes, the limit for a "
                         f"{public_key.size_in_bits()}-bit key is {limit} bytes. Use hybrid encryption.")
    return PKCS1_OAEP.new(public_key, hashAlgo=HASH).encrypt(data)


def oaep_decrypt(private_key, ciphertext: bytes) -> bytes:
    if not private_key.has_private():
        raise ValueError("A private key is required to decrypt.")
    try:
        return PKCS1_OAEP.new(private_key, hashAlgo=HASH).decrypt(ciphertext)
    except ValueError:
        raise ValueError("RSA-OAEP decryption failed: wrong private key or corrupted ciphertext.") from None


def public_pem(key) -> str:
    return key.publickey().export_key().decode()
