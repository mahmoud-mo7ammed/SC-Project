import binascii


def to_hex(data: bytes, group: int = 0) -> str:
    h = data.hex().upper()
    if group <= 0:
        return h
    step = group * 2
    return " ".join(h[i:i + step] for i in range(0, len(h), step))


def from_hex(text: str, name: str = "value", length: int | None = None) -> bytes:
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
    if not data:
        raise ValueError("Cannot tamper with empty data.")
    buf = bytearray(data)
    buf[byte_index % len(buf)] ^= (1 << bit)
    return bytes(buf)


def shorten(text: str, limit: int = 96) -> str:
    if len(text) <= limit:
        return text
    half = (limit - 5) // 2
    return f"{text[:half]} ... {text[-half:]}"
