"""Screens for SHA-256, HMAC and one-time passwords."""

import time
import tkinter as tk
from tkinter import ttk

from ..modern import hashing, otp
from . import theme as T
from .base import Page


class ShaPage(Page):
    KEY = "sha"
    TITLE = "SHA-256"
    SUBTITLE = "Python hashlib  -  one-way fingerprint, 256-bit digest, avalanche effect"
    THEORY_KEY = "sha"

    def build(self):
        self.msg = self.add_text("Message", "Information security is fun", height=2)
        self.msg2 = self.add_text("Second message", "", hint="empty = change one character", height=2)
        self.add_button("Hash", self.hash)
        self.add_button("Avalanche test (small change)", self.avalanche, "secondary")

    def hash(self):
        text = self.get_text(self.msg)
        digest = hashing.sha256_hex(text.encode())
        o = self.out
        o.clear()
        o.h("SHA-256 digest")
        o.kv("Input", repr(text))
        o.kv("Input size", f"{len(text.encode())} bytes")
        o.kv("Digest (hex)", digest, strong=True)
        o.kv("Digest size", "256 bits = 32 bytes = 64 hex digits (always)")
        o.kv("Hash again", hashing.sha256_hex(text.encode()))
        o.ok("Deterministic: the same input always gives the same digest")
        o.note("there is no key and no 'decrypt' - the message cannot be recovered from the digest.")

    def avalanche(self):
        a = self.get_text(self.msg)
        b = self.get_text(self.msg2) or hashing.change_one_character(a)
        if a == b:
            raise ValueError("The two messages are identical - change one character.")
        ha, hb = hashing.sha256_hex(a.encode()), hashing.sha256_hex(b.encode())
        marks = "".join("^" if x != y else " " for x, y in zip(ha, hb))
        diff_bits = hashing.bit_difference(ha, hb)
        o = self.out
        o.clear()
        o.h("Avalanche effect - tiny input change, completely different digest")
        o.kv("Message A", repr(a))
        o.kv("Message B", repr(b))
        o.kv("SHA-256(A)", ha, strong=True)
        o.kv("SHA-256(B)", hb, strong=True)
        o.kv("Changed hex digits", marks)
        o.kv("Bits changed", f"{diff_bits} of 256  ({diff_bits / 2.56:.1f} %, ideal about 50 %)")
        o.check(ha != hb, "A one-character change gives an unrelated digest")


class HmacPage(Page):
    KEY = "hmac"
    TITLE = "HMAC-SHA256"
    SUBTITLE = "Python hmac  -  keyed hash for integrity and message authentication"
    THEORY_KEY = "hmac"

    def build(self):
        self.msg = self.add_text("Message", "Pay 250 EGP to supplier #17", height=2)
        self.key = self.add_entry("Secret key", hashing.generate_hmac_key().hex(),
                                  hint="shared by sender and receiver",
                                  extra=[("Random key", self.new_key)])
        self.tag = self.add_entry("Tag to verify (hex)", "", hint="filled by Generate")
        self.add_button("Generate HMAC", self.generate)
        self.add_button("Verify tag", self.verify, "secondary")
        self.add_button("Modified message test", self.tamper_message, "danger", line=1)
        self.add_button("Wrong key test", self.wrong_key, "danger", line=1)

    def new_key(self):
        self.key.set(hashing.generate_hmac_key().hex())

    def _key(self):
        return self.require(self.key.get(), "Secret key").encode()

    def generate(self):
        msg = self.get_text(self.msg).encode()
        tag = hashing.hmac_sha256(self._key(), msg)
        self.tag.set(tag)
        o = self.out
        o.clear()
        o.h("Sender computes the HMAC")
        o.kv("Message", msg.decode())
        o.kv("Key", self.key.get())
        o.kv("HMAC-SHA256 tag", tag, strong=True)
        o.kv("Plain SHA-256", hashing.sha256_hex(msg))
        o.note("the tag differs from the plain hash because it depends on the secret key.")

    def verify(self):
        msg = self.get_text(self.msg).encode()
        tag = self.require(self.tag.get(), "Tag")
        ok = hashing.hmac_verify(self._key(), msg, tag)
        o = self.out
        o.clear()
        o.h("Receiver verifies the HMAC (constant-time comparison)")
        o.kv("Message", msg.decode())
        o.kv("Received tag", tag)
        o.kv("Recomputed tag", hashing.hmac_sha256(self._key(), msg))
        o.check(ok, "Tag valid - message is authentic and unchanged" if ok
                else "Tag does NOT match - message or key is wrong")

    def tamper_message(self):
        key = self._key()
        msg = self.get_text(self.msg)
        tag = hashing.hmac_sha256(key, msg.encode())
        forged = msg.replace("250", "950") if "250" in msg else msg + "!"
        o = self.out
        o.clear()
        o.h("Attacker changes the message but cannot recompute the tag")
        o.kv("Original message", msg)
        o.kv("Tag sent", tag)
        o.kv("Message received", forged, strong=True)
        ok = hashing.hmac_verify(key, forged.encode(), tag)
        o.check(ok, "Verification passed" if ok else "Verification failed: message was modified")
        if not ok:
            o.ok("Expected failure: integrity violation detected")

    def wrong_key(self):
        key = self._key()
        msg = self.get_text(self.msg).encode()
        tag = hashing.hmac_sha256(key, msg)
        wrong = hashing.generate_hmac_key().hex().encode()
        o = self.out
        o.clear()
        o.h("Verification with a different key")
        o.kv("Message", msg.decode())
        o.kv("Tag (correct key)", tag)
        o.kv("Wrong key", wrong.decode())
        o.kv("Tag with wrong key", hashing.hmac_sha256(wrong, msg))
        ok = hashing.hmac_verify(wrong, msg, tag)
        o.check(ok, "Verification passed" if ok else "Verification failed: key does not match")
        if not ok:
            o.ok("Expected failure: only holders of the right key can create valid tags")


class OtpPage(Page):
    KEY = "otp"
    TITLE = "One-Time Passwords  (HOTP / TOTP)"
    SUBTITLE = "pyotp library, RFC 4226 / RFC 6238  -  6 digits, 30-second time step"
    THEORY_KEY = "otp"

    def build(self):
        self.client_counter = 0
        self.secret = self.add_entry("Shared secret (Base32)", otp.new_secret(),
                                     hint="random TEST secret",
                                     extra=[("New secret", self.new_secret)])
        # live TOTP display
        self._label("Current TOTP code", "what the phone app shows")
        self.live = tk.StringVar(value="------")
        live = ttk.Frame(self.form, style="Card.TFrame")
        live.grid(row=self._row, column=1, sticky="w", pady=5)
        tk.Label(live, textvariable=self.live, font=T.FONT_CODE_BIG, fg=T.ACCENT, bg=T.CARD).pack(side="left")
        self.live_info = tk.StringVar()
        tk.Label(live, textvariable=self.live_info, font=T.FONT, fg=T.MUTED, bg=T.CARD).pack(side="left", padx=14)
        self._row += 1

        self.code = self.add_entry("Code to verify", "", hint="6 digits", width=12,
                                   extra=[("Paste current code", self.paste_current)])
        self.counter = self.add_entry("HOTP server counter", "0", hint="next expected counter", width=12)

        self.add_button("Verify TOTP code", self.verify_totp)
        self.add_button("Valid code test", self.valid_test, "secondary")
        self.add_button("Invalid code test", self.invalid_test, "danger")
        self.add_button("Expired code test", self.expired_test, "danger")
        self.add_button("otpauth URI", self.show_uri, "secondary")
        self.add_button("HOTP: device generates code", self.hotp_generate, "secondary", line=1)
        self.add_button("HOTP: server verifies", self.hotp_verify, "secondary", line=1)
        self.add_button("HOTP replay test", self.hotp_replay, "danger", line=1)
        self.add_button("HOTP out-of-sync test", self.hotp_resync, "danger", line=1)
        self._tick()

    # live display ---------------------------------------------------------------
    def _tick(self):
        try:
            code = otp.totp_code(self.secret.get())
            self.live.set(f"{code[:3]} {code[3:]}")
            self.live_info.set(f"valid for {otp.seconds_remaining():>2} s more   |   time step {otp.time_step()}")
        except ValueError as exc:
            self.live.set("------")
            self.live_info.set(str(exc))
        self.after(1000, self._tick)

    def _secret(self):
        return "".join(self.secret.get().split()).upper()

    def new_secret(self):
        self.secret.set(otp.new_secret())
        self.client_counter = 0
        self.counter.set("0")
        self.out.clear()
        self.out.h("New shared secret created (enrolment)")
        self.out.kv("Secret (Base32)", self._secret())
        self.out.note("HOTP counters were reset to 0 for the new secret.")

    def paste_current(self):
        self.code.set(otp.totp_code(self._secret()))

    def show_uri(self):
        o = self.out
        o.clear()
        o.h("Enrolment URI (normally shown as a QR code)")
        o.kv("otpauth URI", otp.provisioning_uri(self._secret()))
        o.note("type the secret manually into Google/Microsoft Authenticator to see the same codes. "
               "Test secret only - never a real account.")

    # TOTP -----------------------------------------------------------------------
    def _totp_report(self, code, for_time=None, title="Server verifies the TOTP code"):
        now = time.time()
        ok = otp.totp_verify(self._secret(), code, for_time=for_time)
        o = self.out
        o.h(title)
        o.kv("Submitted code", code or "(empty)")
        o.kv("Server time step", str(otp.time_step(now)))
        o.kv("Accepted window", "previous, current and next step (+/- 30 s clock drift)")
        o.check(ok, "Code accepted" if ok else "Code rejected")
        return ok

    def verify_totp(self):
        code = self.require(self.code.get(), "Code to verify")
        self.out.clear()
        if not code.strip().isdigit() or len(code.strip()) != 6:
            self.out.h("Server verifies the TOTP code")
            self.out.bad("Code must be exactly 6 digits")
            return
        self._totp_report(code.strip())

    def valid_test(self):
        code = otp.totp_code(self._secret())
        self.code.set(code)
        self.out.clear()
        self.out.kv("Code from device", code)
        self._totp_report(code, title="Valid code: device and server share the secret and the time")

    def invalid_test(self):
        real = otp.totp_code(self._secret())
        wrong = f"{(int(real) + 123457) % 1_000_000:06d}"
        self.code.set(wrong)
        self.out.clear()
        self.out.kv("Correct code now", real)
        self._totp_report(wrong, title="Invalid code: attacker guesses a code")
        self.out.ok("Expected failure: a guessed code is rejected (1 in 1,000,000 chance)")

    def expired_test(self):
        now = time.time()
        old_time = now - 90
        old = otp.totp_code(self._secret(), old_time)
        prev = otp.totp_code(self._secret(), now - 30)
        self.code.set(old)
        o = self.out
        o.clear()
        o.h("Expired code: generated 90 seconds (3 time steps) ago")
        o.kv("Old code", f"{old}   (time step {otp.time_step(old_time)})")
        ok_old = otp.totp_verify(self._secret(), old)
        o.check(ok_old, "Accepted" if ok_old else "Rejected: outside the time window (expired)")
        if not ok_old:
            o.ok("Expected failure: expired codes cannot be reused later")
        o.h("Code from the previous step (30 s ago) - inside the drift window")
        o.kv("Previous code", f"{prev}   (time step {otp.time_step(now - 30)})")
        ok_prev = otp.totp_verify(self._secret(), prev)
        o.check(ok_prev, "Accepted: valid_window = 1 tolerates small clock differences"
                if ok_prev else "Rejected")

    # HOTP -----------------------------------------------------------------------
    def _server_counter(self):
        try:
            value = int(self.counter.get().strip())
        except ValueError:
            raise ValueError("HOTP server counter must be a whole number.") from None
        if value < 0:
            raise ValueError("HOTP server counter must be 0 or more.")
        return value

    def hotp_generate(self):
        code = otp.hotp_code(self._secret(), self.client_counter)
        o = self.out
        o.clear()
        o.h("Device presses the button -> next HOTP code")
        o.kv("Device counter", str(self.client_counter))
        o.kv("HOTP code", code, strong=True)
        self.code.set(code)
        self.client_counter += 1
        o.kv("Device counter now", str(self.client_counter))

    def hotp_verify(self):
        code = self.require(self.code.get(), "Code to verify").strip()
        server = self._server_counter()
        match = otp.hotp_verify(self._secret(), code, server, look_ahead=3)
        o = self.out
        o.clear()
        o.h("Server verifies the HOTP code (look-ahead window = 3)")
        o.kv("Submitted code", code)
        o.kv("Server counter", f"{server}  (checks {server} .. {server + 3})")
        if match is None:
            o.bad("Code rejected")
        else:
            self.counter.set(str(match + 1))
            o.ok(f"Code accepted at counter {match}")
            o.kv("Server counter now", f"{match + 1}  (this code can never be used again)")

    def hotp_replay(self):
        secret = self._secret()
        server = self._server_counter()
        code = otp.hotp_code(secret, server)
        o = self.out
        o.clear()
        o.h("Replay attack: the same HOTP code is submitted twice")
        o.kv("Code", f"{code}  (counter {server})")
        first = otp.hotp_verify(secret, code, server)
        o.check(first is not None, "1st use: accepted")
        server = (first + 1) if first is not None else server
        self.counter.set(str(server))
        self.client_counter = max(self.client_counter, server)
        second = otp.hotp_verify(secret, code, server)
        o.check(second is not None, "2nd use: accepted" if second is not None
                else "2nd use: rejected - counter already moved on")
        if second is None:
            o.ok("Expected failure: a used code is invalid (replay protection)")

    def hotp_resync(self):
        secret = self._secret()
        server = self._server_counter()
        o = self.out
        o.clear()
        o.h("Device and server out of sync")
        o.line(f"  User pressed the button 2 extra times; device is at counter {server + 2}.", "dim")
        ahead = otp.hotp_code(secret, server + 2)
        m = otp.hotp_verify(secret, ahead, server, look_ahead=3)
        o.kv("Code at counter +2", ahead)
        o.check(m is not None, f"Accepted inside look-ahead window -> server re-synchronises to {server + 3}")
        far = otp.hotp_code(secret, server + 6)
        m2 = otp.hotp_verify(secret, far, server, look_ahead=3)
        o.kv("Code at counter +6", far)
        o.check(m2 is not None, "Accepted" if m2 is not None
                else "Rejected: outside the look-ahead window (out of window)")
        if m2 is None:
            o.ok("Expected failure: codes too far ahead are refused")
        o.note("the server counter field was not changed by this demo.")
