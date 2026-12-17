from .common import letters_only

PAD = "X"


def column_order(key: str) -> list[int]:
    k = "".join(key.split()).upper()
    if len(k) < 2 or not k.isalnum():
        raise ValueError("Key must be at least 2 letters or digits, for example ZEBRAS or 4312.")
    return sorted(range(len(k)), key=lambda i: (k[i], i))


def make_grid(plaintext: str, key: str) -> tuple[list[str], int]:
    cols = len(column_order(key))
    text = letters_only(plaintext)
    if not text:
        raise ValueError("The message must contain at least one letter A-Z.")
    padding = (-len(text)) % cols
    text += PAD * padding
    rows = [text[i:i + cols] for i in range(0, len(text), cols)]
    return rows, padding


def encrypt(plaintext: str, key: str) -> str:
    order = column_order(key)
    rows, _ = make_grid(plaintext, key)
    return "".join("".join(row[c] for row in rows) for c in order)


def decrypt(ciphertext: str, key: str) -> str:
    order = column_order(key)
    cols = len(order)
    text = letters_only(ciphertext)
    if not text:
        raise ValueError("The ciphertext must contain letters A-Z.")
    if len(text) % cols:
        raise ValueError(f"Ciphertext length ({len(text)}) must be a multiple of the key length ({cols}).")
    nrows = len(text) // cols
    columns = [""] * cols
    for read_index, col in enumerate(order):
        columns[col] = text[read_index * nrows:(read_index + 1) * nrows]
    return "".join(columns[c][r] for r in range(nrows) for c in range(cols))


def format_grid(plaintext: str, key: str) -> str:
    k = "".join(key.split()).upper()
    order = column_order(k)
    rank = [0] * len(order)
    for position, col in enumerate(order, start=1):
        rank[col] = position
    rows, _ = make_grid(plaintext, k)
    lines = ["  ".join(k), "  ".join(str(r) for r in rank), "  ".join("-" * len(k))]
    lines += ["  ".join(row) for row in rows]
    return "\n".join(lines)
