"""Screens for DES and AES-GCM."""

import secrets

from ..modern import aes_gcm, des_course, des_lib
from ..utils import flip_bit, from_hex, to_hex
from .base import Page


class DesPage(Page):
    KEY = "des"
    TITLE = "DES  -  message encryption"
    SUBTITLE = "pycryptodome DES in CBC mode, random IV, PKCS#7 padding  (educational only)"
    THEORY_KEY = "des"

    def build(self):
        self.msg = self.add_text("Message", "Exam results are published on Sunday.")
        self.key = self.add_entry("Key (16 hex digits)", to_hex(des_lib.generate_key()),
                                  hint="8 bytes = 56 key bits + 8 parity bits",
                                  extra=[("New random key", self.new_key)])
        self.add_button("Encrypt + decrypt", self.round_trip)
        self.add_button("Wrong key test", self.wrong_key, "danger")

    def new_key(self):
        self.key.set(to_hex(des_lib.generate_key()))

    def round_trip(self):
        pt = self.require(self.get_text(self.msg), "Message").encode()
        key = from_hex(self.key.get(), "DES key", des_lib.KEY_SIZE)
        iv, ct = des_lib.encrypt(pt, key)
        rec = des_lib.decrypt(iv, ct, key)
        pad_n = len(ct) - len(pt)
        o = self.out
        o.clear()
        o.h("DES-CBC  -  encrypt then decrypt")
        o.kv("Plaintext", pt.decode())
        o.kv("Plaintext bytes", f"{len(pt)} bytes")
        o.kv("PKCS#7 padding", f"{pad_n} byte(s) of value {pad_n:02X} -> {len(ct)} bytes = {len(ct) // 8} blocks")
        o.kv("Key", to_hex(key, 1))
        o.kv("IV (random, public)", to_hex(iv, 1))
        o.kv("Ciphertext (hex)", to_hex(ct, 8), strong=True)
        o.kv("Recovered plaintext", rec.decode(), strong=True)
        o.check(rec == pt, "Decryption returns the original plaintext")
        o.note("encrypt again and the ciphertext changes because the IV is new each time.")

    def wrong_key(self):
        pt = self.require(self.get_text(self.msg), "Message").encode()
        key = from_hex(self.key.get(), "DES key", des_lib.KEY_SIZE)
        iv, ct = des_lib.encrypt(pt, key)
        wrong = bytearray(key)
        wrong[0] ^= 0x02           # change one key bit that is not a parity bit
        wrong = bytes(wrong)
        o = self.out
        o.clear()
        o.h("DES  -  decrypt with a wrong key")
        o.kv("Correct key", to_hex(key, 1))
        o.kv("Wrong key", to_hex(wrong, 1))
        o.kv("Ciphertext", to_hex(ct, 8))
        try:
            garbage = des_lib.decrypt(iv, ct, wrong)
        except ValueError as exc:
            o.bad(str(exc))
            o.note("the original message is NOT recovered.")
        else:
            o.kv("Output", repr(garbage))
            o.bad("Output is garbage - the message is not recovered")
            o.note("DES-CBC has no integrity check, so sometimes garbage passes the padding check. "
                   "AES-GCM always detects a wrong key.")


class DesRoundsPage(Page):
    KEY = "des_rounds"
    TITLE = "DES  -  round inspector"
    SUBTITLE = "Course-style implementation of one 64-bit block: Feistel rounds step by step, checked against the library"
    THEORY_KEY = "des"
    OUTPUT_HEIGHT = 18

    def build(self):
        self.block = self.add_entry("Plaintext block (16 hex)", "0123456789ABCDEF", width=24,
                                    extra=[("Random block", lambda: self.block.set(secrets.token_hex(8).upper()))])
        self.key = self.add_entry("Key (16 hex)", "133457799BBCDFF1", width=24,
                                  extra=[("Random key", lambda: self.key.set(secrets.token_hex(8).upper()))])
        self.add_button("Run 16 rounds", self.run)

    def run(self):
        block_hex = "".join(self.block.get().split())
        key_hex = "".join(self.key.get().split())
        ct_hex, d = des_course.encrypt_block(block_hex, key_hex)
        back = des_course.decrypt_block(ct_hex, key_hex)
        lib = to_hex(des_lib.encrypt_block_ecb(from_hex(block_hex, "Block", 8), from_hex(key_hex, "Key", 8)))
        bs = des_course.bits_str
        r1 = d["rounds"][0]
        o = self.out
        o.clear()
        o.h("Key schedule (PC-1, rotate, PC-2) -> 16 round keys of 48 bits")
        for i, k in enumerate(d["subkeys"], start=1):
            o.line(f"  K{i:<2} = {des_course.bits_to_hex(k)}   {bs(k, 6)}")
        o.h("Initial permutation IP")
        o.kv("IP(block)", bs(d["ip"]))
        o.kv("L0", bs(r1["L_in"]))
        o.kv("R0", bs(r1["R_in"]))
        o.h("Round 1 in detail:  f(R0, K1)")
        o.kv("1. Expansion E(R0)", bs(r1["expanded"], 6) + "   (32 -> 48 bits)")
        o.kv("   K1", bs(r1["K"], 6))
        o.kv("2. XOR with K1", bs(r1["xored"], 6))
        o.kv("3. S-box output", bs(r1["sbox"]) + "   (48 -> 32 bits)")
        o.kv("4. Permutation P", bs(r1["f"]) + "   = f(R0, K1)")
        o.kv("L1 = R0", bs(r1["L"]))
        o.kv("R1 = L0 XOR f", bs(r1["R"]), strong=True)
        o.h("All 16 rounds  (L_i = R_(i-1),  R_i = L_(i-1) XOR f(R_(i-1), K_i))")
        o.line("  round   L_i        R_i", "dim")
        for r in d["rounds"]:
            o.line(f"  {r['round']:>5}   {des_course.bits_to_hex(r['L'])}   {des_course.bits_to_hex(r['R'])}")
        o.h("Result")
        o.kv("Swap + final perm. IP^-1", ct_hex, strong=True)
        o.kv("pycryptodome DES", lib)
        o.check(lib == ct_hex, "Course implementation matches the established library")
        o.kv("Decrypt (keys reversed)", back)
        o.check(back == block_hex.upper(), "Decryption with reversed round keys returns the plaintext block")


class AesPage(Page):
    KEY = "aes"
    TITLE = "AES-GCM"
    SUBTITLE = "Authenticated encryption with pycryptodome  -  fresh 12-byte nonce for every message"
    THEORY_KEY = "aes"

    def build(self):
        self.msg = self.add_text("Message", "Transfer 500 EGP to account 1234 - test data")
        self.aad = self.add_entry("Associated data (AAD)", "header: msg-id=42",
                                  hint="optional, not encrypted but authenticated")
        self.size = self.add_combo("Key size", ["128", "192", "256"], "256", on_change=self.new_key)
        self.key = self.add_entry("Key (hex)", to_hex(aes_gcm.generate_key(256)),
                                  extra=[("Generate key", self.new_key)])
        self.add_button("Encrypt + decrypt", self.round_trip)
        self.add_button("Encrypt same message twice", self.twice, "secondary")
        self.add_button("Wrong key test", self.wrong_key, "danger", line=1)
        self.add_button("Modified ciphertext test", self.tamper, "danger", line=1)
        self.add_button("Modified AAD test", self.tamper_aad, "danger", line=1)

    # helpers ------------------------------------------------------------------
    def new_key(self):
        self.key.set(to_hex(aes_gcm.generate_key(int(self.size.get()))))

    def _inputs(self):
        pt = self.require(self.get_text(self.msg), "Message").encode()
        key = from_hex(self.key.get(), "AES key")
        aes_gcm.check_key(key)
        self.size.set(str(len(key) * 8))
        return pt, key, self.aad.get().encode()

    def _show_encryption(self, pt, key, aad, nonce, ct, tag):
        o = self.out
        o.kv("Plaintext", pt.decode())
        o.kv("AAD", aad.decode() or "(none)")
        o.kv("Key", f"AES-{len(key) * 8}  {to_hex(key, 4)}")
        o.kv("Rounds", str(aes_gcm.ROUNDS[len(key) * 8]))
        o.kv("Nonce (12 B, random)", to_hex(nonce, 4))
        o.kv("Ciphertext", to_hex(ct, 4), strong=True)
        o.kv("Tag (16 B)", to_hex(tag, 4))

    # actions ------------------------------------------------------------------
    def round_trip(self):
        pt, key, aad = self._inputs()
        nonce, ct, tag = aes_gcm.encrypt(pt, key, aad)
        rec = aes_gcm.decrypt(key, nonce, ct, tag, aad)
        o = self.out
        o.clear()
        o.h("AES-GCM  -  encrypt then decrypt")
        self._show_encryption(pt, key, aad, nonce, ct, tag)
        o.kv("Recovered plaintext", rec.decode(), strong=True)
        o.check(rec == pt, "Tag verified and plaintext recovered")

    def twice(self):
        pt, key, aad = self._inputs()
        o = self.out
        o.clear()
        o.h("Same key, same message, two encryptions")
        for i in (1, 2):
            nonce, ct, tag = aes_gcm.encrypt(pt, key, aad)
            o.kv(f"#{i} nonce", to_hex(nonce, 4))
            o.kv(f"#{i} ciphertext", to_hex(ct, 4))
        o.ok("A new random nonce is used every time, so the ciphertexts differ")
        o.note("re-using a nonce with the same key would leak P1 XOR P2 and allow tag forgery. "
               "The app also keeps a guard that refuses a repeated (key, nonce) pair.")

    def wrong_key(self):
        pt, key, aad = self._inputs()
        nonce, ct, tag = aes_gcm.encrypt(pt, key, aad)
        wrong = aes_gcm.generate_key(len(key) * 8)
        o = self.out
        o.clear()
        o.h("AES-GCM  -  decrypt with an incorrect key")
        self._show_encryption(pt, key, aad, nonce, ct, tag)
        o.kv("Wrong key", to_hex(wrong, 4))
        try:
            aes_gcm.decrypt(wrong, nonce, ct, tag, aad)
            o.bad("Unexpected: decryption succeeded")
        except ValueError as exc:
            o.bad(str(exc))
            o.ok("Expected failure: no plaintext is released with a wrong key")

    def tamper(self):
        pt, key, aad = self._inputs()
        nonce, ct, tag = aes_gcm.encrypt(pt, key, aad)
        modified = flip_bit(ct, 0, 0)
        o = self.out
        o.clear()
        o.h("AES-GCM  -  attacker flips ONE bit of the ciphertext")
        self._show_encryption(pt, key, aad, nonce, ct, tag)
        o.kv("Modified ciphertext", to_hex(modified, 4), strong=True)
        try:
            aes_gcm.decrypt(key, nonce, modified, tag, aad)
            o.bad("Unexpected: decryption succeeded")
        except ValueError as exc:
            o.bad(str(exc))
            o.ok("Expected failure: the tag detects the modification")

    def tamper_aad(self):
        pt, key, aad = self._inputs()
        nonce, ct, tag = aes_gcm.encrypt(pt, key, aad)
        changed = aad + b" (edited)"
        o = self.out
        o.clear()
        o.h("AES-GCM  -  attacker edits the associated data")
        self._show_encryption(pt, key, aad, nonce, ct, tag)
        o.kv("AAD received", changed.decode(), strong=True)
        try:
            aes_gcm.decrypt(key, nonce, ct, tag, changed)
            o.bad("Unexpected: decryption succeeded")
        except ValueError as exc:
            o.bad(str(exc))
            o.ok("Expected failure: AAD is authenticated even though it is not encrypted")
