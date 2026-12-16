"""One-Time Passwords with the pyotp library (RFC 4226 HOTP, RFC 6238 TOTP).

HOTP: code = Truncate(HMAC-SHA1(secret, counter)) mod 10^6
      The counter increases after each use; the server accepts a small
      look-ahead window to re-synchronise if the user pressed the button
      without logging in.
TOTP: HOTP where counter = floor(unix_time / 30). Both sides need the shared
      secret and roughly synchronised clocks; valid_window=1 accepts the
      previous and next 30-second step to tolerate small clock drift.
"""

import time

import pyotp

INTERVAL = 30
DIGITS = 6


def new_secret() -> str:
    """Random Base32 secret (160 bits) - test data only, never a real account."""
    return pyotp.random_base32(32)


def _clean_secret(secret: str) -> str:
    s = "".join(secret.split()).upper()
    if not s:
        raise ValueError("The shared secret is empty. Click 'New secret'.")
    try:
        pyotp.TOTP(s).now()
    except Exception:
        raise ValueError("The shared secret must be valid Base32 (letters A-Z and digits 2-7).") from None
    return s


def _clean_code(code: str) -> str | None:
    c = "".join(str(code).split())
    return c if (len(c) == DIGITS and c.isdigit()) else None


# ------------------------------------------------------------------ TOTP
def totp_code(secret: str, for_time: float | None = None) -> str:
    totp = pyotp.TOTP(_clean_secret(secret), digits=DIGITS, interval=INTERVAL)
    return totp.at(for_time if for_time is not None else time.time())


def totp_verify(secret: str, code: str, for_time: float | None = None, valid_window: int = 1) -> bool:
    c = _clean_code(code)
    if c is None:
        return False
    totp = pyotp.TOTP(_clean_secret(secret), digits=DIGITS, interval=INTERVAL)
    return totp.verify(c, for_time=for_time if for_time is not None else time.time(),
                       valid_window=valid_window)


def seconds_remaining(now: float | None = None) -> int:
    now = time.time() if now is None else now
    return INTERVAL - int(now) % INTERVAL


def time_step(now: float | None = None) -> int:
    now = time.time() if now is None else now
    return int(now) // INTERVAL


def provisioning_uri(secret: str, account: str = "student@example.com", issuer: str = "CryptoLab Demo") -> str:
    """otpauth:// URI that an authenticator app can import (as a QR code)."""
    return pyotp.TOTP(_clean_secret(secret)).provisioning_uri(name=account, issuer_name=issuer)


# ------------------------------------------------------------------ HOTP
def hotp_code(secret: str, counter: int) -> str:
    if counter < 0:
        raise ValueError("Counter must be 0 or more.")
    return pyotp.HOTP(_clean_secret(secret), digits=DIGITS).at(counter)


def hotp_verify(secret: str, code: str, counter: int, look_ahead: int = 3) -> int | None:
    """Check counter, counter+1 ... counter+look_ahead.

    Return the counter value that matched (the server then stores match + 1 so
    the same code can never be used again), or None if nothing matched.
    """
    c = _clean_code(code)
    if c is None:
        return None
    hotp = pyotp.HOTP(_clean_secret(secret), digits=DIGITS)
    for candidate in range(counter, counter + look_ahead + 1):
        if hotp.verify(c, counter=candidate):
            return candidate
    return None
