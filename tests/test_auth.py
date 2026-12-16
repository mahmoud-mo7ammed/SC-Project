"""SHA-256, HMAC and OTP."""

import time

import pytest

from cryptolab.modern import hashing, otp

RFC_SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"   # base32("12345678901234567890"), RFC test key


# ------------------------------------------------------------------ SHA-256
@pytest.mark.parametrize("data, digest", [
    (b"abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
    (b"", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
])
def test_sha256_vectors(data, digest):
    assert hashing.sha256_hex(data) == digest


def test_sha256_avalanche():
    a = "Information security is fun"
    b = hashing.change_one_character(a)
    assert a != b and len(a) == len(b)
    diff = hashing.bit_difference(hashing.sha256_hex(a.encode()), hashing.sha256_hex(b.encode()))
    assert 80 < diff < 176          # about half of 256 bits


# ------------------------------------------------------------------ HMAC
def test_hmac_rfc4231_case2():
    assert hashing.hmac_sha256(b"Jefe", b"what do ya want for nothing?") == (
        "5bdcc146bf60754e6a042426089575c75a003f089d2739839dec58b964ec3843")


def test_hmac_verify_and_failures():
    key = hashing.generate_hmac_key()
    tag = hashing.hmac_sha256(key, b"Pay 250 EGP")
    assert hashing.hmac_verify(key, b"Pay 250 EGP", tag)
    assert not hashing.hmac_verify(key, b"Pay 950 EGP", tag)                       # changed message
    assert not hashing.hmac_verify(hashing.generate_hmac_key(), b"Pay 250 EGP", tag)  # wrong key
    assert not hashing.hmac_verify(key, b"Pay 250 EGP", "not-hex")


def test_hmac_empty_key_refused():
    with pytest.raises(ValueError):
        hashing.hmac_sha256(b"", b"msg")


# ------------------------------------------------------------------ OTP
def test_hotp_rfc4226_vectors():
    expected = ["755224", "287082", "359152", "969429", "338314",
                "254676", "287922", "162583", "399871", "520489"]
    assert [otp.hotp_code(RFC_SECRET, c) for c in range(10)] == expected


def test_totp_rfc6238_vectors():
    # RFC 6238 SHA-1 vectors, last 6 of the 8 digits
    assert otp.totp_code(RFC_SECRET, 59) == "287082"
    assert otp.totp_code(RFC_SECRET, 1111111109) == "081804"
    assert otp.totp_code(RFC_SECRET, 1234567890) == "005924"


def test_totp_valid_invalid_expired():
    secret = otp.new_secret()
    now = time.time()
    assert otp.totp_verify(secret, otp.totp_code(secret, now), for_time=now)
    assert otp.totp_verify(secret, otp.totp_code(secret, now - 30), for_time=now)     # drift window
    assert not otp.totp_verify(secret, otp.totp_code(secret, now - 90), for_time=now)  # expired
    wrong = f"{(int(otp.totp_code(secret, now)) + 1) % 1_000_000:06d}"
    assert not otp.totp_verify(secret, wrong, for_time=now, valid_window=0)
    assert not otp.totp_verify(secret, "12ab56")
    assert not otp.totp_verify(secret, "")


def test_hotp_window_and_replay():
    secret = otp.new_secret()
    assert otp.hotp_verify(secret, otp.hotp_code(secret, 0), 0) == 0
    assert otp.hotp_verify(secret, otp.hotp_code(secret, 0), 1) is None     # replay refused
    assert otp.hotp_verify(secret, otp.hotp_code(secret, 3), 1, look_ahead=3) == 3
    assert otp.hotp_verify(secret, otp.hotp_code(secret, 9), 1, look_ahead=3) is None


def test_bad_secret():
    with pytest.raises(ValueError):
        otp.totp_code("not base32 !!!")
    with pytest.raises(ValueError):
        otp.totp_code("")


def test_provisioning_uri():
    uri = otp.provisioning_uri(RFC_SECRET)
    assert uri.startswith("otpauth://totp/") and f"secret={RFC_SECRET}" in uri
