"""Screens for the classical ciphers (Stage 1 and 2)."""

from ..classical import caesar, monoalphabetic as mono, playfair, transposition
from ..classical.common import ALPHABET, letter_frequencies, letters_only
from .base import Page


class CaesarPage(Page):
    KEY = "caesar"
    TITLE = "Caesar cipher"
    SUBTITLE = "Shift every letter by k positions  -  manual implementation, no libraries"
    THEORY_KEY = "caesar"

    EXAMPLES = [("Attack at dawn!", "3"),
                ("The quick brown fox jumps over the lazy dog", "13")]

    def build(self):
        self.msg = self.add_text("Message", self.EXAMPLES[0][0], hint="plaintext or ciphertext")
        self.key = self.add_entry("Key (shift k)", self.EXAMPLES[0][1], hint="any whole number", width=10)
        self.add_button("Encrypt + decrypt", self.round_trip)
        self.add_button("Decrypt message", self.decrypt_only, "secondary")
        self.add_button("Brute-force attack", self.brute_force, "danger")
        self.add_button("Example 1", lambda: self.example(0), "secondary", line=1)
        self.add_button("Example 2", lambda: self.example(1), "secondary", line=1)

    def example(self, i):
        text, key = self.EXAMPLES[i]
        self.set_text(self.msg, text)
        self.key.set(key)
        self.round_trip()

    def round_trip(self):
        pt = self.require(self.get_text(self.msg), "Message")
        k = self.key.get()
        ct = caesar.encrypt(pt, k)
        rec = caesar.decrypt(ct, k)
        o = self.out
        o.clear()
        o.h("Caesar  -  encrypt then decrypt")
        o.kv("Plaintext", pt)
        o.kv("Key", f"{k.strip()}  (shift = {caesar.parse_key(k)})")
        o.kv("Plain alphabet", ALPHABET)
        o.kv("Cipher alphabet", caesar.encrypt(ALPHABET, k))
        o.kv("Ciphertext", ct, strong=True)
        o.kv("Recovered plaintext", rec, strong=True)
        o.check(rec == pt, "Decryption returns the original plaintext")
        if caesar.parse_key(k) == 0:
            o.note("a shift of 0 (or 26) leaves the text unchanged.")

    def decrypt_only(self):
        ct = self.require(self.get_text(self.msg), "Message")
        k = self.key.get()
        o = self.out
        o.clear()
        o.h("Caesar  -  decrypt the message box")
        o.kv("Ciphertext", ct)
        o.kv("Key", f"{k.strip()}  (shift = {caesar.parse_key(k)})")
        o.kv("Plaintext", caesar.decrypt(ct, k), strong=True)

    def brute_force(self):
        text = self.require(self.get_text(self.msg), "Message")
        ct = caesar.encrypt(text, self.key.get())
        o = self.out
        o.clear()
        o.h("Weakness: brute-force attack (only 26 possible keys)")
        o.kv("Intercepted ciphertext", ct)
        o.line("The attacker simply tries every key:", "dim")
        for k, guess in caesar.brute_force(ct):
            tag = "ok" if guess == text else "value"
            o.line(f"  k = {k:>2}   {guess}", tag)
        o.note("the correct key is found instantly - Caesar gives no real security.")


class MonoPage(Page):
    KEY = "mono"
    TITLE = "Monoalphabetic substitution"
    SUBTITLE = "Each letter is replaced using a 26-letter key alphabet  -  manual implementation"
    THEORY_KEY = "mono"

    SAMPLE_LONG = ("It was the best of times, it was the worst of times, it was the age of wisdom, "
                   "it was the age of foolishness, it was the epoch of belief, it was the epoch of "
                   "incredulity, it was the season of light, it was the season of darkness.")
    EXAMPLES = [("Meet me near the library at ten", "QWERTYUIOPASDFGHJKLZXCVBNM"),
                (SAMPLE_LONG, mono.key_from_keyword("SECURITY"))]

    def build(self):
        self.msg = self.add_text("Message", self.EXAMPLES[0][0], hint="plaintext or ciphertext")
        self.key = self.add_entry("Key (26 letters)", self.EXAMPLES[0][1],
                                  hint="each letter A-Z once",
                                  extra=[("Random key", self.random_key)])
        self.keyword = self.add_entry("Keyword (optional)", "SECURITY", hint="builds a key",
                                      width=24, extra=[("Build key from keyword", self.from_keyword)])
        self.add_button("Encrypt + decrypt", self.round_trip)
        self.add_button("Decrypt message", self.decrypt_only, "secondary")
        self.add_button("Frequency analysis", self.frequency, "danger")
        self.add_button("Example 1", lambda: self.example(0), "secondary", line=1)
        self.add_button("Example 2", lambda: self.example(1), "secondary", line=1)

    def example(self, i):
        text, key = self.EXAMPLES[i]
        self.set_text(self.msg, text)
        self.key.set(key)
        self.round_trip()

    def random_key(self):
        self.key.set(mono.random_key())
        self.out.clear()
        self.out.h("New random key")
        self._show_mapping(self.key.get())

    def from_keyword(self):
        kw = self.require(self.keyword.get(), "Keyword")
        if not letters_only(kw):
            raise ValueError("Keyword must contain letters.")
        self.key.set(mono.key_from_keyword(kw))
        self.out.clear()
        self.out.h(f"Key built from keyword '{kw.upper()}'")
        self._show_mapping(self.key.get())

    def _show_mapping(self, key):
        self.out.kv("Plain  alphabet", ALPHABET)
        self.out.kv("Cipher alphabet", mono.validate_key(key), strong=True)

    def round_trip(self):
        pt = self.require(self.get_text(self.msg), "Message")
        key = self.key.get()
        ct = mono.encrypt(pt, key)
        rec = mono.decrypt(ct, key)
        o = self.out
        o.clear()
        o.h("Monoalphabetic  -  encrypt then decrypt")
        self._show_mapping(key)
        o.kv("Plaintext", pt)
        o.kv("Ciphertext", ct, strong=True)
        o.kv("Recovered plaintext", rec, strong=True)
        o.check(rec == pt, "Decryption returns the original plaintext")

    def decrypt_only(self):
        ct = self.require(self.get_text(self.msg), "Message")
        o = self.out
        o.clear()
        o.h("Monoalphabetic  -  decrypt the message box")
        self._show_mapping(self.key.get())
        o.kv("Ciphertext", ct)
        o.kv("Plaintext", mono.decrypt(ct, self.key.get()), strong=True)

    def frequency(self):
        pt = self.require(self.get_text(self.msg), "Message")
        ct = mono.encrypt(pt, self.key.get())
        o = self.out
        o.clear()
        o.h("Weakness: frequency analysis")
        o.kv("Ciphertext", ct)
        n = len(letters_only(ct))
        o.kv("Letters counted", str(n))
        if n < 60:
            o.note("short text - use Example 2 (a longer paragraph) for a clearer result.")
        key = self.key.get()
        o.line("")
        o.line("  rank  ciphertext letter  count   share   is really plaintext", "dim")
        for i, (c, count, share) in enumerate(letter_frequencies(ct)[:8], start=1):
            o.line(f"  {i:>4}  {c:^17}  {count:>5}  {share:5.1f} %   {mono.decrypt(c, key):^19}")
        o.kv("English order", "E T A O I N S H R D L U")
        o.note("the same plaintext letter always gives the same ciphertext letter, "
               "so the frequency pattern of English survives and reveals the key.")


class PlayfairPage(Page):
    KEY = "playfair"
    TITLE = "Playfair cipher"
    SUBTITLE = "Encrypts letter pairs with a 5x5 key matrix  -  manual implementation"
    THEORY_KEY = "playfair"

    EXAMPLES = [("Hide the gold in the tree stump", "PLAYFAIR EXAMPLE"),
                ("Balloon meeting tomorrow at six", "MONARCHY")]

    def build(self):
        self.msg = self.add_text("Message", self.EXAMPLES[0][0], hint="plaintext or ciphertext")
        self.key = self.add_entry("Keyword", self.EXAMPLES[0][1], width=30)
        self.add_button("Encrypt + decrypt", self.round_trip)
        self.add_button("Decrypt message", self.decrypt_only, "secondary")
        self.add_button("Example 1", lambda: self.example(0), "secondary", line=1)
        self.add_button("Example 2", lambda: self.example(1), "secondary", line=1)

    def example(self, i):
        text, key = self.EXAMPLES[i]
        self.set_text(self.msg, text)
        self.key.set(key)
        self.round_trip()

    def round_trip(self):
        pt = self.require(self.get_text(self.msg), "Message")
        kw = self.key.get()
        ct, matrix, steps = playfair.encrypt_with_steps(pt, kw)
        prepared = "".join(s[0] for s in steps)
        rec = playfair.decrypt(ct, kw)
        o = self.out
        o.clear()
        o.h("Playfair  -  key matrix")
        o.block(playfair.format_matrix(matrix), "strong", indent=4)
        o.h("Normalisation and padding")
        o.kv("Original", pt)
        o.kv("Letters only, J->I", letters_only(pt).replace("J", "I"))
        o.kv("Digraphs (with fillers)", " ".join(s[0] for s in steps))
        o.h("Encryption pair by pair")
        for pair, rule, result in steps:
            o.line(f"  {pair} -> {result}   ({rule})")
        o.h("Result")
        o.kv("Ciphertext", " ".join(s[2] for s in steps), strong=True)
        o.kv("Decrypted (raw)", rec, strong=True)
        o.kv("Fillers removed (guess)", playfair.remove_fillers(rec))
        o.check(rec == prepared, "Decryption returns the normalised plaintext (including X fillers)")

    def decrypt_only(self):
        ct = self.require(self.get_text(self.msg), "Message")
        kw = self.key.get()
        rec = playfair.decrypt(ct, kw)
        o = self.out
        o.clear()
        o.h("Playfair  -  decrypt the message box")
        o.block(playfair.format_matrix(playfair.build_matrix(kw)), "strong", indent=4)
        o.kv("Ciphertext", ct)
        o.kv("Decrypted (raw)", rec, strong=True)
        o.kv("Fillers removed (guess)", playfair.remove_fillers(rec))


class TranspositionPage(Page):
    KEY = "transposition"
    TITLE = "Columnar transposition"
    SUBTITLE = "Write in rows, read columns in key order  -  manual implementation"
    THEORY_KEY = "transposition"

    EXAMPLES = [("We are discovered, flee at once", "ZEBRAS"),
                ("Meet me at the main gate after the exam", "4312")]

    def build(self):
        self.msg = self.add_text("Message", self.EXAMPLES[0][0], hint="plaintext or ciphertext")
        self.key = self.add_entry("Key", self.EXAMPLES[0][1], hint="letters or digits", width=24)
        self.add_button("Encrypt + decrypt", self.round_trip)
        self.add_button("Decrypt message", self.decrypt_only, "secondary")
        self.add_button("Example 1", lambda: self.example(0), "secondary", line=1)
        self.add_button("Example 2", lambda: self.example(1), "secondary", line=1)

    def example(self, i):
        text, key = self.EXAMPLES[i]
        self.set_text(self.msg, text)
        self.key.set(key)
        self.round_trip()

    def round_trip(self):
        pt = self.require(self.get_text(self.msg), "Message")
        key = self.key.get()
        rows, padding = transposition.make_grid(pt, key)
        ct = transposition.encrypt(pt, key)
        rec = transposition.decrypt(ct, key)
        nrows = len(rows)
        o = self.out
        o.clear()
        o.h("Columnar transposition  -  grid (row 2 = read order)")
        o.block(transposition.format_grid(pt, key), "strong", indent=4)
        o.kv("Normalised plaintext", letters_only(pt))
        o.kv("Padding added", f"{padding} x 'X' to complete the last row")
        o.h("Result")
        o.kv("Ciphertext", ct, strong=True)
        o.kv("Ciphertext by column", " ".join(ct[i:i + nrows] for i in range(0, len(ct), nrows)))
        o.kv("Recovered plaintext", rec, strong=True)
        o.check(rec == "".join(rows), "Decryption returns the normalised plaintext (with padding)")

    def decrypt_only(self):
        ct = self.require(self.get_text(self.msg), "Message")
        o = self.out
        o.clear()
        o.h("Columnar transposition  -  decrypt the message box")
        o.kv("Ciphertext", ct)
        o.kv("Plaintext", transposition.decrypt(ct, self.key.get()), strong=True)
        o.note("trailing X letters are padding added during encryption.")
