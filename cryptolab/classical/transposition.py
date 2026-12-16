"""Columnar transposition cipher (manual implementation).

The letters are NOT changed, only their order.

Encryption
  1. Normalise: upper-case, keep only letters A-Z.
  2. Write the text row by row under the key, one column per key character.
  3. Pad the last row with 'X' so the grid is a full rectangle.
  4. Read the columns in alphabetical order of the key characters
     (equal characters are read left to right).

Example, key ZEBRAS (order 6 3 2 4 1 5):
     Z E B R A S
     W E A R E D
     I S C O V E
     R E D X X X     <- 3 padding X's
  Read column A, B, E, R, S, Z  ->  EVX ACD ESE ROX DEX WIR

Decryption reverses this. The trailing X padding is visible in the result
because the receiver cannot tell padding from a real final X.
"""

from .common import letters_only

PAD = "X"


def column_order(key: str) -> list[int]:
    """Return the column indices in the order they are read.

    Key may contain letters and/or digits, e.g. "ZEBRAS" or "4312".
    """
    k = "".join(key.split()).upper()
    if len(k) < 2 or not k.isalnum():
        raise ValueError("Key must be at least 2 letters or digits, for example ZEBRAS or 4312.")
    return sorted(range(len(k)), key=lambda i: (k[i], i))


def make_grid(plaintext: str, key: str) -> tuple[list[str], int]:
    """Return (rows, padding_count) for the normalised, padded plaintext."""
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
    for read_index, col in enumerate(order):  # cut the ciphertext back into columns
        columns[col] = text[read_index * nrows:(read_index + 1) * nrows]
    return "".join(columns[c][r] for r in range(nrows) for c in range(cols))


def format_grid(plaintext: str, key: str) -> str:
    """Pretty grid for the GUI: key, read order, then the rows."""
    k = "".join(key.split()).upper()
    order = column_order(k)
    rank = [0] * len(order)
    for position, col in enumerate(order, start=1):
        rank[col] = position
    rows, _ = make_grid(plaintext, k)
    lines = ["  ".join(k), "  ".join(str(r) for r in rank), "  ".join("-" * len(k))]
    lines += ["  ".join(row) for row in rows]
    return "\n".join(lines)
