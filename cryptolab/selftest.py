"""Quick self-checks against published test vectors.

Used by the "Run self-test" button on the Home screen (Stage 5: testing).
The full test suite lives in tests/ and runs with pytest.
"""

import os
import time

from .classical import caesar, monoalphabetic, playfair, transposition
from .modern import aes_gcm, des_course, des_lib, hashing, hybrid, otp, rsa_tools
from .utils import flip_bit


def _expect_error(fn) -> bool:
    try:
        fn()
    except ValueError:
        return True
    return False


def _checks():
    yield "Caesar: HELLO, k=3 -> KHOOR", lambda: caesar.encrypt("HELLO", 3) == "KHOOR"
    yield "Monoalphabetic round trip (random key)", lambda: (
        lambda k: monoalphabetic.decrypt(monoalphabetic.encrypt("Hello, World", k), k) == "Hello, World"
    )(monoalphabetic.random_key())
    yield "Playfair textbook vector (PLAYFAIR EXAMPLE)", lambda: (
        playfair.encrypt("Hide the gold in the tree stump", "playfair example")
        == "BMODZBXDNABEKUDMUIXMMOUVIF")
    yield "Columnar transposition vector (ZEBRAS)", lambda: (
        transposition.encrypt("WE ARE DISCOVERED", "ZEBRAS") == "EVXACDESEROXDEXWIR")
    yield "DES course implementation: FIPS vector 85E813540F0AB405", lambda: (
        des_course.encrypt_block("0123456789ABCDEF", "133457799BBCDFF1")[0] == "85E813540F0AB405")

    def des_vs_lib():
        k, p = os.urandom(8), os.urandom(8)
        return des_course.encrypt_block(p.hex(), k.hex())[0] == des_lib.encrypt_block_ecb(p, k).hex().upper()
    yield "DES course implementation == pycryptodome (random block)", des_vs_lib

    def des_cbc():
        k = des_lib.generate_key()
        iv, ct = des_lib.encrypt(b"round trip", k)
        return des_lib.decrypt(iv, ct, k) == b"round trip"
    yield "DES-CBC library round trip", des_cbc

    def aes_ok():
        k = aes_gcm.generate_key(256)
        n, c, t = aes_gcm.encrypt(b"data", k, b"aad")
        return aes_gcm.decrypt(k, n, c, t, b"aad") == b"data"
    yield "AES-256-GCM round trip", aes_ok

    def aes_tamper():
        k = aes_gcm.generate_key(128)
        n, c, t = aes_gcm.encrypt(b"data", k)
        return _expect_error(lambda: aes_gcm.decrypt(k, n, flip_bit(c), t))
    yield "AES-GCM rejects modified ciphertext", aes_tamper

    def aes_wrong_key():
        k = aes_gcm.generate_key(128)
        n, c, t = aes_gcm.encrypt(b"data", k)
        return _expect_error(lambda: aes_gcm.decrypt(aes_gcm.generate_key(128), n, c, t))
    yield "AES-GCM rejects wrong key", aes_wrong_key

    yield "Toy RSA (61, 53, e=17, m=65) -> d=2753, c=2790", lambda: (
        lambda r: (r["d"], r["c"], r["m_recovered"]) == (2753, 2790, 65))(rsa_tools.toy_rsa(61, 53, 17, 65))

    keys = {}

    def rsa_oaep():
        keys["a"] = rsa_tools.generate_keypair(2048)
        ct = rsa_tools.oaep_encrypt(keys["a"].publickey(), b"hi")
        return rsa_tools.oaep_decrypt(keys["a"], ct) == b"hi"
    yield "RSA-2048-OAEP round trip", rsa_oaep

    def hybrid_ok():
        pkg, _ = hybrid.encrypt(keys["a"].publickey(), b"x" * 5000)
        return hybrid.decrypt(keys["a"], pkg)[0] == b"x" * 5000
    yield "Hybrid AES-GCM + RSA-OAEP round trip (5000 bytes)", hybrid_ok

    def hybrid_wrong():
        pkg, _ = hybrid.encrypt(keys["a"].publickey(), b"secret")
        other = rsa_tools.generate_keypair(2048)
        return _expect_error(lambda: hybrid.decrypt(other, pkg))
    yield "Hybrid rejects wrong private key", hybrid_wrong

    yield "SHA-256('abc') FIPS 180 vector", lambda: hashing.sha256_hex(b"abc") == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
    yield "HMAC-SHA256 RFC 4231 test case 2", lambda: hashing.hmac_sha256(
        b"Jefe", b"what do ya want for nothing?") == (
        "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843")

    rfc_secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"  # base32 of "12345678901234567890" (RFC test key)
    yield "HOTP RFC 4226 vectors (counter 0 -> 755224, 1 -> 287082)", lambda: (
        otp.hotp_code(rfc_secret, 0) == "755224" and otp.hotp_code(rfc_secret, 1) == "287082")
    yield "TOTP RFC 6238 vector (T=59 s -> 287082)", lambda: otp.totp_code(rfc_secret, 59) == "287082"
    yield "TOTP rejects an expired code (90 s old)", lambda: (
        lambda s: not otp.totp_verify(s, otp.totp_code(s, time.time() - 90)))(otp.new_secret())


def run():
    """Return a list of (name, passed, detail)."""
    results = []
    for name, fn in _checks():
        try:
            passed = bool(fn())
            detail = ""
        except Exception as exc:  # noqa: BLE001 - report, do not crash
            passed, detail = False, str(exc)
        results.append((name, passed, detail))
    return results


if __name__ == "__main__":
    res = run()
    for name, passed, detail in res:
        print(f"[{'PASS' if passed else 'FAIL'}] {name} {detail}")
    print(f"{sum(p for _, p, _ in res)}/{len(res)} checks passed")
