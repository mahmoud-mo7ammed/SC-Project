"""Playfair cipher (manual implementation).

Key matrix: 5x5 grid built from the keyword (duplicates removed) followed by the
remaining letters. I and J share one cell, so the grid has 25 letters.

Normalisation and padding (needed because Playfair works on letter PAIRS):
  1. Upper-case the text and keep only letters A-Z; replace J with I.
  2. Split into pairs. If both letters of a pair are the same, insert the filler
     'X' after the first letter (use 'Q' if the letter itself is X).
  3. If one letter is left at the end, pad it with 'X' (or 'Q' after an X).

Rules for each pair (a, b):
  * same row     -> take the letter to the RIGHT of each (wrap around)
  * same column  -> take the letter BELOW each (wrap around)
  * rectangle    -> take the letter in the same row but the other letter's column
Decryption uses left / up instead of right / down. Fillers cannot be removed with
certainty, so remove_fillers() is only a best guess.
"""

from .common import ALPHABET, letters_only

GRID_ALPHABET = ALPHABET.replace("J", "")  # 25 letters


def build_matrix(keyword: str) -> list[list[str]]:
    seen: list[str] = []
    for ch in letters_only(keyword).replace("J", "I") + GRID_ALPHABET:
        if ch not in seen:
            seen.append(ch)
    return [seen[r * 5:(r + 1) * 5] for r in range(5)]


def _positions(matrix):
    return {ch: (r, c) for r, row in enumerate(matrix) for c, ch in enumerate(row)}


def _filler_for(letter: str) -> str:
    return "Q" if letter == "X" else "X"


def prepare_plaintext(text: str) -> list[str]:
    """Normalise the plaintext and split it into digraphs (letter pairs)."""
    letters = letters_only(text).replace("J", "I")
    if not letters:
        raise ValueError("The message must contain at least one letter A-Z.")
    pairs: list[str] = []
    i = 0
    while i < len(letters):
        a = letters[i]
        b = letters[i + 1] if i + 1 < len(letters) else None
        if b is None:                 # odd length: pad the last letter
            pairs.append(a + _filler_for(a))
            i += 1
        elif a == b:                  # double letter: insert filler, re-use b next time
            pairs.append(a + _filler_for(a))
            i += 1
        else:
            pairs.append(a + b)
            i += 2
    return pairs


def _transform_pair(pair: str, matrix, pos, direction: int) -> tuple[str, str]:
    """direction = +1 for encryption, -1 for decryption. Returns (result, rule)."""
    a, b = pair
    ra, ca = pos[a]
    rb, cb = pos[b]
    if ra == rb:
        return matrix[ra][(ca + direction) % 5] + matrix[rb][(cb + direction) % 5], "same row"
    if ca == cb:
        return matrix[(ra + direction) % 5][ca] + matrix[(rb + direction) % 5][cb], "same column"
    return matrix[ra][cb] + matrix[rb][ca], "rectangle"


def encrypt_with_steps(plaintext: str, keyword: str):
    """Return (ciphertext, matrix, steps) where steps = [(pair, rule, result)]."""
    matrix = build_matrix(keyword)
    pos = _positions(matrix)
    steps = []
    for pair in prepare_plaintext(plaintext):
        result, rule = _transform_pair(pair, matrix, pos, +1)
        steps.append((pair, rule, result))
    return "".join(s[2] for s in steps), matrix, steps


def encrypt(plaintext: str, keyword: str) -> str:
    return encrypt_with_steps(plaintext, keyword)[0]


def decrypt(ciphertext: str, keyword: str) -> str:
    """Decrypt Playfair ciphertext. Result still contains the X/Q fillers."""
    letters = letters_only(ciphertext).replace("J", "I")
    if not letters:
        raise ValueError("The ciphertext must contain letters A-Z.")
    if len(letters) % 2:
        raise ValueError("Playfair ciphertext must have an even number of letters.")
    matrix = build_matrix(keyword)
    pos = _positions(matrix)
    out = []
    for i in range(0, len(letters), 2):
        out.append(_transform_pair(letters[i:i + 2], matrix, pos, -1)[0])
    return "".join(out)


def remove_fillers(text: str) -> str:
    """Best-guess removal of the padding letters added by prepare_plaintext()."""
    out = []
    n = len(text)
    for i, ch in enumerate(text):
        is_second_of_pair = i % 2 == 1
        between_same = 0 < i < n - 1 and text[i - 1] == text[i + 1]
        if is_second_of_pair and between_same and ch == _filler_for(text[i - 1]):
            continue  # filler between a doubled letter
        if i == n - 1 and is_second_of_pair and ch == _filler_for(text[i - 1]):
            continue  # padding at the end
        out.append(ch)
    return "".join(out)


def format_matrix(matrix) -> str:
    return "\n".join("  ".join(row) for row in matrix)
