"""RSA (toy + OAEP) and hybrid encryption."""

import pytest

from cryptolab.modern import hybrid, rsa_tools


@pytest.fixture(scope="module")
def bob():
    return rsa_tools.generate_keypair(2048)


@pytest.fixture(scope="module")
def eve():
    return rsa_tools.generate_keypair(2048)


# ------------------------------------------------------------------ toy RSA
def test_toy_rsa_classic_example():
    r = rsa_tools.toy_rsa(61, 53, 17, 65)
    assert (r["n"], r["phi"], r["d"], r["c"], r["m_recovered"]) == (3233, 3120, 2753, 2790, 65)
    assert r["check"] == 1


def test_toy_rsa_small_example():
    r = rsa_tools.toy_rsa(5, 11, 3, 7)
    assert (r["n"], r["phi"], r["d"], r["c"], r["m_recovered"]) == (55, 40, 27, 13, 7)


def test_square_and_multiply_matches_pow():
    for base, exp, mod in [(65, 17, 3233), (2790, 2753, 3233), (7, 560, 561)]:
        assert rsa_tools.square_and_multiply(base, exp, mod)[0] == pow(base, exp, mod)


@pytest.mark.parametrize("p, q, e, m", [
    (60, 53, 17, 65),     # p not prime
    (61, 61, 17, 65),     # p == q
    (61, 53, 30, 65),     # gcd(e, phi) != 1
    (61, 53, 17, 5000),   # m >= n
])
def test_toy_rsa_invalid(p, q, e, m):
    with pytest.raises(ValueError):
        rsa_tools.toy_rsa(p, q, e, m)


# ------------------------------------------------------------------ RSA-OAEP
def test_oaep_round_trip_and_randomised(bob):
    c1 = rsa_tools.oaep_encrypt(bob.publickey(), b"hello")
    c2 = rsa_tools.oaep_encrypt(bob.publickey(), b"hello")
    assert c1 != c2 and len(c1) == 256
    assert rsa_tools.oaep_decrypt(bob, c1) == b"hello"


def test_oaep_size_limit(bob):
    assert rsa_tools.max_message_len(bob) == 190
    rsa_tools.oaep_encrypt(bob.publickey(), b"a" * 190)
    with pytest.raises(ValueError, match="too long"):
        rsa_tools.oaep_encrypt(bob.publickey(), b"a" * 191)


def test_oaep_wrong_private_key(bob, eve):
    ct = rsa_tools.oaep_encrypt(bob.publickey(), b"hello")
    with pytest.raises(ValueError):
        rsa_tools.oaep_decrypt(eve, ct)


def test_oaep_public_key_cannot_decrypt(bob):
    ct = rsa_tools.oaep_encrypt(bob.publickey(), b"hello")
    with pytest.raises(ValueError):
        rsa_tools.oaep_decrypt(bob.publickey(), ct)


def test_small_keys_refused():
    with pytest.raises(ValueError):
        rsa_tools.generate_keypair(1024)


# ------------------------------------------------------------------ hybrid
@pytest.mark.parametrize("size", [1, 500, 100_000])
def test_hybrid_round_trip(bob, size):
    data = bytes(range(256)) * (size // 256) + b"z" * (size % 256)
    package, key = hybrid.encrypt(bob.publickey(), data)
    plain, recovered_key = hybrid.decrypt(bob, package)
    assert plain == data and recovered_key == key


def test_hybrid_wrong_private_key(bob, eve):
    package, _ = hybrid.encrypt(bob.publickey(), b"for Bob only")
    with pytest.raises(ValueError):
        hybrid.decrypt(eve, package)


def test_hybrid_tampered_ciphertext(bob):
    package, _ = hybrid.encrypt(bob.publickey(), b"for Bob only")
    package.ciphertext = bytes([package.ciphertext[0] ^ 1]) + package.ciphertext[1:]
    with pytest.raises(ValueError):
        hybrid.decrypt(bob, package)
