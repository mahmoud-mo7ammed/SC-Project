"""Step-by-step DES on ONE 64-bit block (course-style implementation).

This file exists to *show* how DES works: the key schedule, the Feistel
structure and the four operations of a round (Expansion, XOR, S-box
substitution, Permutation). It is checked against the pycryptodome library in
the tests. Real messages are encrypted with the library (see des_lib.py).

Bits are stored as Python lists of 0/1 so each step can be printed.
All tables are the standard ones from FIPS 46-3 (positions start at 1).
"""

# ---------------------------------------------------------------- tables
IP = [58, 50, 42, 34, 26, 18, 10, 2,
      60, 52, 44, 36, 28, 20, 12, 4,
      62, 54, 46, 38, 30, 22, 14, 6,
      64, 56, 48, 40, 32, 24, 16, 8,
      57, 49, 41, 33, 25, 17, 9, 1,
      59, 51, 43, 35, 27, 19, 11, 3,
      61, 53, 45, 37, 29, 21, 13, 5,
      63, 55, 47, 39, 31, 23, 15, 7]

# Final permutation = inverse of IP
FP = [0] * 64
for _out, _in in enumerate(IP, start=1):
    FP[_in - 1] = _out

E = [32, 1, 2, 3, 4, 5,
     4, 5, 6, 7, 8, 9,
     8, 9, 10, 11, 12, 13,
     12, 13, 14, 15, 16, 17,
     16, 17, 18, 19, 20, 21,
     20, 21, 22, 23, 24, 25,
     24, 25, 26, 27, 28, 29,
     28, 29, 30, 31, 32, 1]

P = [16, 7, 20, 21, 29, 12, 28, 17,
     1, 15, 23, 26, 5, 18, 31, 10,
     2, 8, 24, 14, 32, 27, 3, 9,
     19, 13, 30, 6, 22, 11, 4, 25]

PC1 = [57, 49, 41, 33, 25, 17, 9,
       1, 58, 50, 42, 34, 26, 18,
       10, 2, 59, 51, 43, 35, 27,
       19, 11, 3, 60, 52, 44, 36,
       63, 55, 47, 39, 31, 23, 15,
       7, 62, 54, 46, 38, 30, 22,
       14, 6, 61, 53, 45, 37, 29,
       21, 13, 5, 28, 20, 12, 4]

PC2 = [14, 17, 11, 24, 1, 5,
       3, 28, 15, 6, 21, 10,
       23, 19, 12, 4, 26, 8,
       16, 7, 27, 20, 13, 2,
       41, 52, 31, 37, 47, 55,
       30, 40, 51, 45, 33, 48,
       44, 49, 39, 56, 34, 53,
       46, 42, 50, 36, 29, 32]

SHIFTS = [1, 1, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 1]

SBOX = [
    # S1
    [[14, 4, 13, 1, 2, 15, 11, 8, 3, 10, 6, 12, 5, 9, 0, 7],
     [0, 15, 7, 4, 14, 2, 13, 1, 10, 6, 12, 11, 9, 5, 3, 8],
     [4, 1, 14, 8, 13, 6, 2, 11, 15, 12, 9, 7, 3, 10, 5, 0],
     [15, 12, 8, 2, 4, 9, 1, 7, 5, 11, 3, 14, 10, 0, 6, 13]],
    # S2
    [[15, 1, 8, 14, 6, 11, 3, 4, 9, 7, 2, 13, 12, 0, 5, 10],
     [3, 13, 4, 7, 15, 2, 8, 14, 12, 0, 1, 10, 6, 9, 11, 5],
     [0, 14, 7, 11, 10, 4, 13, 1, 5, 8, 12, 6, 9, 3, 2, 15],
     [13, 8, 10, 1, 3, 15, 4, 2, 11, 6, 7, 12, 0, 5, 14, 9]],
    # S3
    [[10, 0, 9, 14, 6, 3, 15, 5, 1, 13, 12, 7, 11, 4, 2, 8],
     [13, 7, 0, 9, 3, 4, 6, 10, 2, 8, 5, 14, 12, 11, 15, 1],
     [13, 6, 4, 9, 8, 15, 3, 0, 11, 1, 2, 12, 5, 10, 14, 7],
     [1, 10, 13, 0, 6, 9, 8, 7, 4, 15, 14, 3, 11, 5, 2, 12]],
    # S4
    [[7, 13, 14, 3, 0, 6, 9, 10, 1, 2, 8, 5, 11, 12, 4, 15],
     [13, 8, 11, 5, 6, 15, 0, 3, 4, 7, 2, 12, 1, 10, 14, 9],
     [10, 6, 9, 0, 12, 11, 7, 13, 15, 1, 3, 14, 5, 2, 8, 4],
     [3, 15, 0, 6, 10, 1, 13, 8, 9, 4, 5, 11, 12, 7, 2, 14]],
    # S5
    [[2, 12, 4, 1, 7, 10, 11, 6, 8, 5, 3, 15, 13, 0, 14, 9],
     [14, 11, 2, 12, 4, 7, 13, 1, 5, 0, 15, 10, 3, 9, 8, 6],
     [4, 2, 1, 11, 10, 13, 7, 8, 15, 9, 12, 5, 6, 3, 0, 14],
     [11, 8, 12, 7, 1, 14, 2, 13, 6, 15, 0, 9, 10, 4, 5, 3]],
    # S6
    [[12, 1, 10, 15, 9, 2, 6, 8, 0, 13, 3, 4, 14, 7, 5, 11],
     [10, 15, 4, 2, 7, 12, 9, 5, 6, 1, 13, 14, 0, 11, 3, 8],
     [9, 14, 15, 5, 2, 8, 12, 3, 7, 0, 4, 10, 1, 13, 11, 6],
     [4, 3, 2, 12, 9, 5, 15, 10, 11, 14, 1, 7, 6, 0, 8, 13]],
    # S7
    [[4, 11, 2, 14, 15, 0, 8, 13, 3, 12, 9, 7, 5, 10, 6, 1],
     [13, 0, 11, 7, 4, 9, 1, 10, 14, 3, 5, 12, 2, 15, 8, 6],
     [1, 4, 11, 13, 12, 3, 7, 14, 10, 15, 6, 8, 0, 5, 9, 2],
     [6, 11, 13, 8, 1, 4, 10, 7, 9, 5, 0, 15, 14, 2, 3, 12]],
    # S8
    [[13, 2, 8, 4, 6, 15, 11, 1, 10, 9, 3, 14, 5, 0, 12, 7],
     [1, 15, 13, 8, 10, 3, 7, 4, 12, 5, 6, 11, 0, 14, 9, 2],
     [7, 11, 4, 1, 9, 12, 14, 2, 0, 6, 10, 13, 15, 3, 5, 8],
     [2, 1, 14, 7, 4, 10, 8, 13, 15, 12, 9, 0, 3, 5, 6, 11]],
]


# ---------------------------------------------------------------- bit helpers
def hex_to_bits(hex_text: str, nbits: int = 64) -> list[int]:
    cleaned = "".join(hex_text.split())
    if len(cleaned) != nbits // 4:
        raise ValueError(f"Expected exactly {nbits // 4} hex digits ({nbits} bits).")
    try:
        value = int(cleaned, 16)
    except ValueError:
        raise ValueError("Value must be hexadecimal (0-9, A-F).") from None
    return [(value >> (nbits - 1 - i)) & 1 for i in range(nbits)]


def bits_to_hex(bits: list[int]) -> str:
    value = 0
    for b in bits:
        value = (value << 1) | b
    return f"{value:0{len(bits) // 4}X}"


def bits_str(bits: list[int], group: int = 4) -> str:
    s = "".join(map(str, bits))
    return " ".join(s[i:i + group] for i in range(0, len(s), group))


def permute(bits: list[int], table: list[int]) -> list[int]:
    return [bits[pos - 1] for pos in table]


def xor(a: list[int], b: list[int]) -> list[int]:
    return [x ^ y for x, y in zip(a, b)]


def rotate_left(bits: list[int], n: int) -> list[int]:
    return bits[n:] + bits[:n]


# ---------------------------------------------------------------- DES parts
def generate_subkeys(key_bits: list[int]) -> list[list[int]]:
    """Key schedule: PC-1 (64 -> 56 bits), 16 left rotations, PC-2 (56 -> 48 bits)."""
    k56 = permute(key_bits, PC1)
    c, d = k56[:28], k56[28:]
    subkeys = []
    for shift in SHIFTS:
        c, d = rotate_left(c, shift), rotate_left(d, shift)
        subkeys.append(permute(c + d, PC2))
    return subkeys


def sbox_substitution(bits48: list[int]) -> list[int]:
    """Split 48 bits into eight 6-bit groups; each S-box turns 6 bits into 4 bits.

    Row    = first and last bit of the group (0-3)
    Column = the middle four bits (0-15)
    """
    out = []
    for i in range(8):
        chunk = bits48[i * 6:(i + 1) * 6]
        row = (chunk[0] << 1) | chunk[5]
        col = (chunk[1] << 3) | (chunk[2] << 2) | (chunk[3] << 1) | chunk[4]
        value = SBOX[i][row][col]
        out += [(value >> (3 - j)) & 1 for j in range(4)]
    return out


def feistel_f(right: list[int], subkey: list[int], trace: dict | None = None) -> list[int]:
    """The DES round function f(R, K)."""
    expanded = permute(right, E)           # 1. Expansion 32 -> 48 bits
    mixed = xor(expanded, subkey)          # 2. XOR with the 48-bit round key
    substituted = sbox_substitution(mixed) # 3. S-boxes 48 -> 32 bits (non-linear)
    permuted = permute(substituted, P)     # 4. Permutation P (spreads the bits)
    if trace is not None:
        trace.update(expanded=expanded, xored=mixed, sbox=substituted, f=permuted)
    return permuted


def _run_rounds(block_bits: list[int], subkeys: list[list[int]]):
    """Initial permutation, 16 Feistel rounds, swap, final permutation."""
    ip = permute(block_bits, IP)
    left, right = ip[:32], ip[32:]
    rounds = []
    for i, k in enumerate(subkeys, start=1):
        detail = {}
        f_out = feistel_f(right, k, detail)
        new_left, new_right = right, xor(left, f_out)   # L_i = R_(i-1),  R_i = L_(i-1) XOR f(R_(i-1), K_i)
        rounds.append({"round": i, "L_in": left, "R_in": right, "K": k,
                       "L": new_left, "R": new_right, **detail})
        left, right = new_left, new_right
    output = permute(right + left, FP)  # note the final swap R16 L16
    return output, ip, rounds


def encrypt_block(plain_hex: str, key_hex: str):
    """Encrypt one 64-bit block. Returns (cipher_hex, details)."""
    key_bits = hex_to_bits(key_hex)
    subkeys = generate_subkeys(key_bits)
    out, ip, rounds = _run_rounds(hex_to_bits(plain_hex), subkeys)
    return bits_to_hex(out), {"ip": ip, "rounds": rounds, "subkeys": subkeys}


def decrypt_block(cipher_hex: str, key_hex: str) -> str:
    """Decrypt one block: identical structure, subkeys used in REVERSE order."""
    subkeys = generate_subkeys(hex_to_bits(key_hex))
    out, _, _ = _run_rounds(hex_to_bits(cipher_hex), subkeys[::-1])
    return bits_to_hex(out)
