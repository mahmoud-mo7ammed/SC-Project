"""Small helpers shared by the modern-crypto modules and the GUI."""

import binascii


def to_hex(data: bytes, group: int = 0) -> str:
    """Return upper-case hex. If group > 0, insert a space every `group` bytes."""
    h = data.hex().upper()
    if group <= 0:
        return h
    step = group * 2
    return " ".join(h[i:i + step] for i in range(0, len(h), step))


def from_hex(text: str, name: str = "value", length: int | None = None) -> bytes:
    """Parse hex typed by a user (spaces allowed) and give a clear error if it is wrong.

    length: expected number of BYTES, or None for any length.
    """
    cleaned = "".join(text.split())
    if cleaned.lower().startswith("0x"):
        cleaned = cleaned[2:]
    if not cleaned:
        raise ValueError(f"{name} is empty.")
    try:
        data = binascii.unhexlify(cleaned)
    except (binascii.Error, ValueError):
        raise ValueError(f"{name} must be hexadecimal (0-9, A-F) with an even number of digits.") from None
    if length is not None and len(data) != length:
        raise ValueError(f"{name} must be exactly {length} bytes ({length * 2} hex digits); got {len(data)} bytes.")
    return data


def flip_bit(data: bytes, byte_index: int = 0, bit: int = 0) -> bytes:
    """Return a copy of `data` with one bit inverted (used to simulate tampering)."""
    if not data:
        raise ValueError("Cannot tamper with empty data.")
    buf = bytearray(data)
    buf[byte_index % len(buf)] ^= (1 << bit)
    return bytes(buf)


def shorten(text: str, limit: int = 96) -> str:
    """Shorten long strings for display (keeps the start and the end)."""
    if len(text) <= limit:
        return text
    half = (limit - 5) // 2
    return f"{text[:half]} ... {text[-half:]}"
