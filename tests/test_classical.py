"""Classical ciphers: at least two examples each, plus invalid input handling."""

import pytest

from cryptolab.classical import caesar, monoalphabetic as mono, playfair, transposition
from cryptolab.classical.common import letters_only


# ------------------------------------------------------------------ Caesar
@pytest.mark.parametrize("plain, key, cipher", [
    ("HELLO", 3, "KHOOR"),                                   # example 1
    ("Attack at dawn!", 3, "Dwwdfn dw gdzq!"),                # example 2: case + punctuation kept
    ("The quick brown fox", 13, "Gur dhvpx oebja sbk"),       # example 3: ROT13
    ("xyz", 29, "abc"),                                       # key reduced mod 26
])
def test_caesar_examples(plain, key, cipher):
    assert caesar.encrypt(plain, key) == cipher
    assert caesar.decrypt(cipher, key) == plain


def test_caesar_brute_force_finds_plaintext():
    ct = caesar.encrypt("SECRET MESSAGE", 11)
    assert (11, "SECRET MESSAGE") in caesar.brute_force(ct)


@pytest.mark.parametrize("bad", ["abc", "", "3.5"])
def test_caesar_invalid_key(bad):
    with pytest.raises(ValueError):
        caesar.encrypt("hello", bad)


# ------------------------------------------------------------------ Monoalphabetic
KEY = "QWERTYUIOPASDFGHJKLZXCVBNM"


@pytest.mark.parametrize("plain, cipher", [
    ("HELLO", "ITSSG"),
    ("Meet me at ten", "Dttz dt qz ztf"),
])
def test_mono_examples(plain, cipher):
    assert mono.encrypt(plain, KEY) == cipher
    assert mono.decrypt(cipher, KEY) == plain


def test_mono_keyword_key():
    key = mono.key_from_keyword("SECURITY")
    assert key.startswith("SECURITYABDFG")
    assert sorted(key) == sorted("ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def test_mono_random_key_round_trip():
    k = mono.random_key()
    assert mono.decrypt(mono.encrypt("Any Text 123", k), k) == "Any Text 123"


@pytest.mark.parametrize("bad", ["ABC", "A" * 26, KEY[:-1] + "1"])
def test_mono_invalid_key(bad):
    with pytest.raises(ValueError):
        mono.encrypt("hello", bad)


# ------------------------------------------------------------------ Playfair
def test_playfair_textbook_example():
    ct = playfair.encrypt("Hide the gold in the tree stump", "playfair example")
    assert ct == "BMODZBXDNABEKUDMUIXMMOUVIF"
    assert playfair.decrypt(ct, "playfair example") == "HIDETHEGOLDINTHETREXESTUMP"


def test_playfair_monarchy_example():
    # Stallings: keyword MONARCHY, "balloon" -> BA LX LO ON
    assert playfair.prepare_plaintext("balloon") == ["BA", "LX", "LO", "ON"]
    ct = playfair.encrypt("balloon", "MONARCHY")
    assert ct == "IBSUPMNA"
    rec = playfair.decrypt(ct, "MONARCHY")
    assert rec == "BALXLOON"
    assert playfair.remove_fillers(rec) == "BALLOON"


def test_playfair_odd_length_and_j():
    assert playfair.prepare_plaintext("jam") == ["IA", "MX"]


def test_playfair_double_x_uses_q():
    assert playfair.prepare_plaintext("XX") == ["XQ", "XQ"]


@pytest.mark.parametrize("bad", ["ABC", "123"])
def test_playfair_invalid_ciphertext(bad):
    with pytest.raises(ValueError):
        playfair.decrypt(bad, "KEY")


def test_playfair_empty_plaintext():
    with pytest.raises(ValueError):
        playfair.encrypt("1234 !!", "KEY")


# ------------------------------------------------------------------ Transposition
def test_transposition_zebras():
    ct = transposition.encrypt("WE ARE DISCOVERED", "ZEBRAS")
    assert ct == "EVXACDESEROXDEXWIR"
    assert transposition.decrypt(ct, "ZEBRAS") == "WEAREDISCOVEREDXXX"


def test_transposition_numeric_key():
    pt = "Meet me at the main gate after the exam"
    ct = transposition.encrypt(pt, "4312")
    rec = transposition.decrypt(ct, "4312")
    assert rec.rstrip("X") == letters_only(pt).rstrip("X")
    assert sorted(ct) == sorted(rec)            # same letters, different order


def test_transposition_repeated_key_letters():
    pt = "ATTACKPOSTPONED"
    for key in ("TOMATO", "AAB"):
        assert transposition.decrypt(transposition.encrypt(pt, key), key).startswith(pt)


@pytest.mark.parametrize("key", ["", "A", "KE Y!"])
def test_transposition_invalid_key(key):
    with pytest.raises(ValueError):
        transposition.encrypt("hello", key)


def test_transposition_bad_length():
    with pytest.raises(ValueError):
        transposition.decrypt("ABCDE", "ABC")
