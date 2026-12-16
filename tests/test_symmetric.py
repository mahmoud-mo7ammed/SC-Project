"""DES and AES-GCM, including the required failure cases."""

import os

import pytest

from cryptolab.modern import aes_gcm, des_course, des_lib
from cryptolab.utils import flip_bit


# ------------------------------------------------------------------ DES (course)
def test_des_course_known_vector():
    ct, details = des_course.encrypt_block("0123456789ABCDEF", "133457799BBCDFF1")
    assert ct == "85E813540F0AB405"
    r1 = details["rounds"][0]
    # Values from the well-known worked example (J. Orlin Grabbe, "The DES Algorithm Illustrated")
    assert des_course.bits_str(r1["K"], 6) == "000110 110000 001011 101111 111111 000111 000001 110010"
    assert des_course.bits_str(r1["expanded"], 6) == "011110 100001 010101 010101 011110 100001 010101 010101"
    assert des_course.bits_str(r1["sbox"]) == "0101 1100 1000 0010 1011 0101 1001 0111"
    assert des_course.bits_str(r1["f"]) == "0010 0011 0100 1010 1010 1001 1011 1011"
    assert des_course.bits_str(r1["R"]) == "1110 1111 0100 1010 0110 0101 0100 0100"


def test_des_course_decrypt():
    assert des_course.decrypt_block("85E813540F0AB405", "133457799BBCDFF1") == "0123456789ABCDEF"


def test_des_course_matches_library_on_random_blocks():
    for _ in range(100):
        key, block = os.urandom(8), os.urandom(8)
        ours = des_course.encrypt_block(block.hex(), key.hex())[0]
        assert ours == des_lib.encrypt_block_ecb(block, key).hex().upper()


def test_des_course_invalid_hex():
    with pytest.raises(ValueError):
        des_course.encrypt_block("XYZ", "133457799BBCDFF1")


# ------------------------------------------------------------------ DES (library, CBC)
@pytest.mark.parametrize("msg", [b"Exam results are published on Sunday.", b"12345678", b"x"])
def test_des_cbc_round_trip(msg):
    key = des_lib.generate_key()
    iv, ct = des_lib.encrypt(msg, key)
    assert len(ct) % 8 == 0 and len(ct) > len(msg)        # PKCS#7 always adds 1..8 bytes
    assert des_lib.decrypt(iv, ct, key) == msg


def test_des_cbc_random_iv():
    key = des_lib.generate_key()
    assert des_lib.encrypt(b"same", key) != des_lib.encrypt(b"same", key)


def test_des_cbc_wrong_key_does_not_recover():
    key = bytes.fromhex("133457799BBCDFF1")
    iv, ct = des_lib.encrypt(b"top secret message", key)
    wrong = bytes.fromhex("113457799BBCDFF1")
    try:
        out = des_lib.decrypt(iv, ct, wrong)
    except ValueError:
        return
    assert out != b"top secret message"


def test_des_invalid_key_length():
    with pytest.raises(ValueError):
        des_lib.encrypt(b"hi", b"short")


# ------------------------------------------------------------------ AES-GCM
@pytest.mark.parametrize("bits", [128, 192, 256])
def test_aes_gcm_round_trip_all_key_sizes(bits):
    key = aes_gcm.generate_key(bits)
    assert len(key) * 8 == bits
    nonce, ct, tag = aes_gcm.encrypt(b"plaintext data", key, b"header")
    assert len(nonce) == 12 and len(tag) == 16
    assert aes_gcm.decrypt(key, nonce, ct, tag, b"header") == b"plaintext data"


def test_aes_gcm_wrong_key_fails():
    key = aes_gcm.generate_key(256)
    nonce, ct, tag = aes_gcm.encrypt(b"secret", key)
    with pytest.raises(ValueError, match="Authentication failed"):
        aes_gcm.decrypt(aes_gcm.generate_key(256), nonce, ct, tag)


def test_aes_gcm_modified_ciphertext_fails():
    key = aes_gcm.generate_key(256)
    nonce, ct, tag = aes_gcm.encrypt(b"secret", key)
    with pytest.raises(ValueError):
        aes_gcm.decrypt(key, nonce, flip_bit(ct, 0, 0), tag)


def test_aes_gcm_modified_tag_and_aad_fail():
    key = aes_gcm.generate_key(128)
    nonce, ct, tag = aes_gcm.encrypt(b"secret", key, b"aad")
    with pytest.raises(ValueError):
        aes_gcm.decrypt(key, nonce, ct, flip_bit(tag), b"aad")
    with pytest.raises(ValueError):
        aes_gcm.decrypt(key, nonce, ct, tag, b"aad-changed")


def test_aes_gcm_fresh_nonce_each_time():
    key = aes_gcm.generate_key(256)
    n1, c1, _ = aes_gcm.encrypt(b"same", key)
    n2, c2, _ = aes_gcm.encrypt(b"same", key)
    assert n1 != n2 and c1 != c2


def test_aes_gcm_nonce_reuse_refused():
    key = aes_gcm.generate_key(256)
    nonce = os.urandom(12)
    aes_gcm.encrypt(b"first", key, nonce=nonce)
    with pytest.raises(ValueError, match="nonce reuse"):
        aes_gcm.encrypt(b"second", key, nonce=nonce)


def test_aes_invalid_key_size():
    with pytest.raises(ValueError):
        aes_gcm.encrypt(b"x", b"0123456789")
    with pytest.raises(ValueError):
        aes_gcm.generate_key(100)
