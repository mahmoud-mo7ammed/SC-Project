from .common import ALPHABET, letters_only

GRID_ALPHABET = ALPHABET.replace("J", "")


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
    letters = letters_only(text).replace("J", "I")
    if not letters:
        raise ValueError("The message must contain at least one letter A-Z.")
    pairs: list[str] = []
    i = 0
    while i < len(letters):
        a = letters[i]
        b = letters[i + 1] if i + 1 < len(letters) else None
        if b is None:
            pairs.append(a + _filler_for(a))
            i += 1
        elif a == b:
            pairs.append(a + _filler_for(a))
            i += 1
        else:
            pairs.append(a + b)
            i += 2
    return pairs


def _transform_pair(pair: str, matrix, pos, direction: int) -> tuple[str, str]:
    a, b = pair
    ra, ca = pos[a]
    rb, cb = pos[b]
    if ra == rb:
        return matrix[ra][(ca + direction) % 5] + matrix[rb][(cb + direction) % 5], "same row"
    if ca == cb:
        return matrix[(ra + direction) % 5][ca] + matrix[(rb + direction) % 5][cb], "same column"
    return matrix[ra][cb] + matrix[rb][ca], "rectangle"


def encrypt_with_steps(plaintext: str, keyword: str):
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
    out = []
    n = len(text)
    for i, ch in enumerate(text):
        is_second_of_pair = i % 2 == 1
        between_same = 0 < i < n - 1 and text[i - 1] == text[i + 1]
        if is_second_of_pair and between_same and ch == _filler_for(text[i - 1]):
            continue
        if i == n - 1 and is_second_of_pair and ch == _filler_for(text[i - 1]):
            continue
        out.append(ch)
    return "".join(out)


def format_matrix(matrix) -> str:
    return "\n".join("  ".join(row) for row in matrix)
