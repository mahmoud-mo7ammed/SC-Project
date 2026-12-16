"""Build docs/CryptoLab_Report.docx.

All example values in the tables are computed by the project's own modules
when this script runs, and the figures are the real screenshots in
docs/screenshots/ (taken by tools/capture_screenshots.py).

    .venv\\Scripts\\python.exe tools\\build_report.py
"""

import io
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cryptolab.classical import caesar, monoalphabetic as mono, playfair, transposition  # noqa: E402
from cryptolab.classical.common import letters_only  # noqa: E402
from cryptolab.modern import des_course, rsa_tools  # noqa: E402

SHOTS = ROOT / "docs" / "screenshots"
OUT = ROOT / "docs" / "CryptoLab_Report.docx"

NAVY = RGBColor(0x1F, 0x3A, 0x5F)
ACCENT = RGBColor(0x25, 0x63, 0xEB)
GREY = RGBColor(0x55, 0x5F, 0x6D)
HEADER_FILL = "DCE6F2"
CODE_FILL = "F3F5F9"

TEAM = [("Mahmoud Mohamed Hamdy", "224101560"),
        ("Youssef Mahmoud Salah", "224101567"),
        ("Mohamed Ibrahim Radwan", "224101610")]

doc = Document()
_fig = [0]
_tab = [0]


# ====================================================================== styles
def setup():
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    for side in ("left_margin", "right_margin"):
        setattr(sec, side, Cm(2.2))
    sec.top_margin, sec.bottom_margin = Cm(2.0), Cm(2.0)

    st = doc.styles
    normal = st["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.12

    for name, size, color, before, after in (("Title", 28, NAVY, 0, 6),
                                             ("Heading 1", 16, NAVY, 18, 6),
                                             ("Heading 2", 13, ACCENT, 12, 4),
                                             ("Heading 3", 11.5, NAVY, 10, 3)):
        s = st[name]
        s.font.name = "Calibri"
        s.font.size = Pt(size)
        s.font.bold = name != "Title"
        s.font.color.rgb = color
        rpr = s.element.get_or_add_rPr()
        fonts = rpr.find(qn("w:rFonts"))
        if fonts is None:
            fonts = OxmlElement("w:rFonts")
            rpr.append(fonts)
        for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            fonts.set(qn(attr), "Calibri")
        for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if fonts.get(qn(attr)) is not None:
                del fonts.attrib[qn(attr)]
        pf = s.paragraph_format
        pf.space_before, pf.space_after = Pt(before), Pt(after)
        pf.keep_with_next = True

    cap = st["Caption"]
    cap.font.size = Pt(9)
    cap.font.italic = True
    cap.font.bold = False
    cap.font.color.rgb = GREY

    # footer: page number
    p = sec.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run("CryptoLab  |  Security of Information Systems  |  page ")
    run.font.size, run.font.color.rgb = Pt(8.5), GREY
    _field(p, "PAGE", size=8.5)


def _field(paragraph, instr, size=None):
    run = paragraph.add_run()
    for tag, text in (("begin", None), ("instr", instr), ("separate", None), ("text", "1"), ("end", None)):
        if tag == "instr":
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        elif tag == "text":
            el = OxmlElement("w:t")
            el.text = text
        else:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), tag)
        run._r.append(el)
    if size:
        run.font.size = Pt(size)
        run.font.color.rgb = GREY
    return run


def _shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def _para_shade(p, fill):
    pPr = p._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


# ====================================================================== writers
def h1(text, page_break=False):
    h = doc.add_heading(text, level=1)
    if page_break:
        h.paragraph_format.page_break_before = True
    return h


def h2(text):
    return doc.add_heading(text, level=2)


def h3(text):
    return doc.add_heading(text, level=3)


def _rich(p, text, size=None, mono_font=False):
    """Minimal markup: **bold** and `code`."""
    for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
        if not part:
            continue
        if part.startswith("**"):
            r = p.add_run(part[2:-2])
            r.bold = True
        elif part.startswith("`"):
            r = p.add_run(part[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(9.5)
        else:
            r = p.add_run(part)
        if size and not part.startswith("`"):
            r.font.size = Pt(size)
        if mono_font:
            r.font.name = "Consolas"
    return p


def para(text, italic=False, size=None, align=None):
    p = _rich(doc.add_paragraph(), text, size)
    if italic:
        for r in p.runs:
            r.italic = True
    if align:
        p.alignment = align
    return p


def bullets(items, style="List Bullet"):
    for it in items:
        p = _rich(doc.add_paragraph(style=style), it)
        p.paragraph_format.space_after = Pt(2)


def numbered(items):
    bullets(items, "List Number")


def code(text):
    lines = text.strip("\n").splitlines()
    for i, line in enumerate(lines):
        p = doc.add_paragraph()
        p.paragraph_format.keep_with_next = i < len(lines) - 1
        r = p.add_run(line if line else " ")
        r.font.name = "Consolas"
        r.font.size = Pt(9.5)
        pf = p.paragraph_format
        pf.space_before = Pt(4 if i == 0 else 0)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.0
        pf.left_indent = Cm(0.3)
        _para_shade(p, CODE_FILL)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def table(header, rows, widths=None, caption=None, mono_cols=(), size=9.5):
    if caption:
        _tab[0] += 1
        cp = doc.add_paragraph(f"Table {_tab[0]}. {caption}", style="Caption")
        cp.paragraph_format.keep_with_next = True
    t = doc.add_table(rows=1, cols=len(header))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, text in enumerate(header):
        c = t.rows[0].cells[i]
        c.text = ""
        r = c.paragraphs[0].add_run(text)
        r.bold = True
        r.font.size = Pt(size)
        _shade(c, HEADER_FILL)
    for row in rows:
        cells = t.add_row().cells
        for i, text in enumerate(row):
            cells[i].text = ""
            p = _rich(cells[i].paragraphs[0], str(text), size)
            if i in mono_cols:
                for r in p.runs:
                    r.font.name = "Consolas"
                    r.font.size = Pt(size - 0.5)
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(1)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t


def figure(name, caption, width_cm=15.5, crop_sidebar=True):
    path = SHOTS / f"{name}.png"
    img = Image.open(path)
    if crop_sidebar:
        img = img.crop((230, 0, img.width, img.height))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(buf, width=Cm(width_cm))
    _fig[0] += 1
    c = doc.add_paragraph(f"Figure {_fig[0]}. {caption}  [{name}.png]", style="Caption")
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER


def two_figures(a, b, cap_a, cap_b):
    figure(a, cap_a, width_cm=13.5)
    figure(b, cap_b, width_cm=13.5)


# ====================================================================== content
def cover():
    for _ in range(3):
        doc.add_paragraph()
    p = doc.add_paragraph()
    r = p.add_run("SECURITY OF INFORMATION SYSTEMS  |  COURSE PROJECT")
    r.font.size, r.font.color.rgb, r.bold = Pt(11), GREY, True
    doc.add_paragraph("CryptoLab", style="Title")
    p = doc.add_paragraph()
    r = p.add_run("Cryptographic Demonstration Application")
    r.font.size, r.font.color.rgb = Pt(18), ACCENT
    p = doc.add_paragraph()
    r = p.add_run("Project report: algorithms, security analysis, implementation decisions, "
                  "testing and limitations")
    r.font.size, r.font.color.rgb = Pt(11.5), GREY
    doc.add_paragraph()
    table(["Team member", "Student ID"], TEAM, widths=[9, 5], size=11)
    para("Submission date: ______________________")
    para("Language / platform: Python 3.13, Tkinter desktop GUI, pycryptodome, pyotp, hashlib/hmac")
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    doc.add_heading("Contents", level=1)
    p = doc.add_paragraph()
    _field(p, 'TOC \\o "1-2" \\h \\z \\u')
    para("(Right-click and choose Update Field if the table of contents is empty.)", italic=True, size=9)


def intro():
    h1("1. Introduction", page_break=True)
    para("CryptoLab is a standalone desktop application that lets a user try classical and modern "
         "cryptographic algorithms and see every intermediate result. It covers all five stages of "
         "the project: classical ciphers and DES (stage 1), transposition and AES (stage 2), RSA and "
         "hybrid encryption (stage 3), SHA-256, HMAC and one-time passwords (stage 4), and testing and "
         "integration into one application (stage 5).")
    para("For every algorithm the application shows the input, the key, the ciphertext or digest, the "
         "recovered plaintext or verification result, and the failure cases the specification asks for: "
         "wrong keys, modified ciphertext, modified messages, invalid and expired one-time passwords.")
    h2("1.1 Learning objectives and where they are met")
    table(["Objective", "How the project meets it"], [
        ["Implement and explain classical and modern encryption techniques",
         "Sections 3-6; four classical ciphers written by hand; DES, AES, RSA with established libraries; "
         "a step-by-step DES to explain the rounds."],
        ["Distinguish symmetric, asymmetric, hashing and authentication",
         "The menu is grouped into Classical, Symmetric, Asymmetric and Hash & Auth; Section 2.3 compares them."],
        ["Demonstrate hybrid encryption, message integrity and OTP",
         "Hybrid encryption page (Section 6.3), HMAC page (7.2), OTP page (Section 8)."],
        ["Explain limitations and select appropriate protection",
         "Weaknesses in every section, threats in Section 10, limitations in Section 12."],
    ], widths=[5.5, 11])


def app_overview():
    h1("2. Application overview")
    h2("2.1 How to run")
    code("""
python -m venv .venv
.venv\\Scripts\\activate            (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python main.py                     open the application
python main.py --selftest          19 checks against official test vectors
python -m pytest -v                full test suite (101 tests)
""")
    h2("2.2 User interface")
    para("The main window has a navigation menu on the left that lists every required algorithm and "
         "demonstration. Each screen has two tabs: **Demo** (input fields, action buttons and a results "
         "panel) and **Theory & weaknesses** (the explanation shown in this report). Successful checks are "
         "shown as green PASS lines and failures as red FAIL lines. Buttons named \"... test\" deliberately "
         "trigger a failure case (wrong key, tampering, expired code), and the panel shows that the failure "
         "was detected.")
    figure("01_home_selftest", "Home screen with the navigation menu and the built-in self-test "
                               "(19/19 checks passed).", width_cm=13, crop_sidebar=False)
    h2("2.3 The four families of techniques")
    table(["Family", "Key(s)", "Reversible?", "Provides", "In this app"], [
        ["Symmetric encryption", "one shared secret key", "yes, with the key", "confidentiality",
         "Caesar, Mono, Playfair, Transposition, DES, AES"],
        ["Asymmetric encryption", "public + private key pair", "yes, with the private key",
         "confidentiality without a shared secret, key exchange", "RSA, RSA-OAEP, hybrid"],
        ["Hashing", "no key", "no (one-way)", "integrity fingerprint", "SHA-256"],
        ["Authentication", "shared secret key", "no", "integrity + origin authentication",
         "HMAC, AES-GCM tag, HOTP/TOTP"],
    ], widths=[3.2, 3.2, 2.8, 3.6, 3.8], caption="Comparison of the four families.")
    h2("2.4 Architecture")
    para("The cryptographic code is separated from the user interface so it can be tested on its own:")
    table(["Package / file", "Responsibility"], [
        ["cryptolab/classical/", "Caesar, Monoalphabetic, Playfair, Columnar Transposition - no crypto libraries"],
        ["cryptolab/modern/des_course.py", "Step-by-step DES on one block (key schedule, Feistel rounds) for explanation"],
        ["cryptolab/modern/des_lib.py", "DES-CBC message encryption with pycryptodome"],
        ["cryptolab/modern/aes_gcm.py", "AES-GCM with pycryptodome and a nonce-reuse guard"],
        ["cryptolab/modern/rsa_tools.py", "Toy RSA calculator (by-hand example) and RSA-OAEP"],
        ["cryptolab/modern/hybrid.py", "AES-256-GCM + RSA-OAEP key wrapping"],
        ["cryptolab/modern/hashing.py", "SHA-256 and HMAC-SHA256 (hashlib / hmac)"],
        ["cryptolab/modern/otp.py", "HOTP and TOTP (pyotp)"],
        ["cryptolab/gui/", "Tkinter screens; every button goes through an error handler"],
        ["cryptolab/selftest.py, tests/", "Self-test and 101 pytest tests including a GUI test"],
    ], widths=[5.5, 11], mono_cols=(0,))


# ---------------------------------------------------------------- classical
def classical():
    h1("3. Classical ciphers", page_break=True)
    para("All four classical ciphers are implemented manually in `cryptolab/classical/` without any "
         "cryptographic library. Each screen accepts a message and a key, shows the ciphertext and decrypts "
         "it again, and has **Example 1** and **Example 2** buttons. The examples below were produced by the "
         "application's own code.")

    # Caesar
    h2("3.1 Caesar cipher")
    para("Each letter is shifted by the key k: `C = (P + k) mod 26` and `P = (C - k) mod 26`.")
    para("**Normalisation / padding:** none needed. Upper and lower case are kept and characters that are not "
         "letters are copied unchanged. Any integer key is accepted and reduced mod 26.")
    rows = []
    for pt, k in (("Attack at dawn!", 3), ("The quick brown fox jumps over the lazy dog", 13), ("HELLO", 3)):
        ct = caesar.encrypt(pt, k)
        rows.append([pt, k, ct, caesar.decrypt(ct, k)])
    table(["Plaintext", "Key", "Ciphertext", "Recovered"], rows, widths=[4.6, 1.2, 4.6, 4.6],
          caption="Caesar test examples.", mono_cols=(0, 2, 3))
    para("**Weaknesses:** only 25 useful keys, so the app's Brute-force attack button tries them all instantly; "
         "letter frequencies and word lengths are preserved.")
    two_figures("02_caesar_example1", "04_caesar_bruteforce",
                "Caesar example 1: encryption and decryption.",
                "Caesar weakness: brute force finds the key (green line).")

    # Mono
    h2("3.2 Monoalphabetic substitution")
    para("The key is a permutation of the 26 letters; plaintext letter i is replaced by key letter i. "
         "Keys can be random (OS secure random generator) or built from a keyword (keyword letters first, then "
         "the rest of the alphabet). **Normalisation:** none; case is preserved and non-letters are unchanged. "
         "The key is validated: it must contain every letter exactly once.")
    k1 = "QWERTYUIOPASDFGHJKLZXCVBNM"
    k2 = mono.key_from_keyword("SECURITY")
    rows = []
    for pt, k in (("Meet me near the library at ten", k1), ("It was the best of times", k2)):
        ct = mono.encrypt(pt, k)
        rows.append([pt, k, ct, mono.decrypt(ct, k)])
    table(["Plaintext", "Key", "Ciphertext", "Recovered"], rows, widths=[3.8, 4.6, 3.8, 3.8],
          caption="Monoalphabetic test examples (example 2 uses keyword SECURITY).", mono_cols=(0, 1, 2, 3), size=8.5)
    para("**Weaknesses:** the key space is huge (26! ≈ 4×10^26) so brute force is impossible, but every "
         "plaintext letter always maps to the same ciphertext letter. The frequency pattern of English survives, "
         "and frequency analysis breaks the cipher. The figure below shows that the most frequent ciphertext letters "
         "decrypt to S, T, E, I, O, A, H - the most common letters of the sample text.")
    figure("07_mono_frequency", "Monoalphabetic weakness: frequency analysis of example 2.")

    # Playfair
    h2("3.3 Playfair cipher")
    para("A 5×5 matrix is built from the keyword followed by the remaining letters (I and J share a cell). "
         "The message is processed in pairs: same row → letters to the right; same column → letters below; "
         "otherwise the rectangle rule swaps columns. Decryption uses left and up.")
    para("**Normalisation and padding:** text is upper-cased, only A-Z kept, J replaced by I. A pair may not "
         "contain the same letter twice, so a filler X is inserted (Q if the doubled letter is X), and an odd "
         "final letter is padded with X. After decryption the fillers remain; the app shows a \"best guess\" with "
         "fillers removed, which cannot be exact because a real X looks like a filler.")
    rows = []
    for pt, k in (("Hide the gold in the tree stump", "PLAYFAIR EXAMPLE"), ("Balloon meeting tomorrow at six", "MONARCHY")):
        ct, _m, steps = playfair.encrypt_with_steps(pt, k)
        rec = playfair.decrypt(ct, k)
        rows.append([pt, k, " ".join(s[0] for s in steps), ct, rec])
    table(["Plaintext", "Keyword", "Digraphs", "Ciphertext", "Decrypted (raw)"], rows,
          widths=[3.2, 2.4, 4.0, 3.3, 3.3], caption="Playfair test examples.", mono_cols=(2, 3, 4), size=8.5)
    code("Matrix for keyword PLAYFAIR EXAMPLE:\n" + playfair.format_matrix(playfair.build_matrix("PLAYFAIR EXAMPLE")))
    para("**Weaknesses:** it is still a substitution on pairs - only 600 possible digraphs, so digraph frequency "
         "analysis (TH, HE, IN...) breaks it; a pair and its reverse encrypt to reversed results; a letter never "
         "encrypts to itself.")
    figure("08_playfair_example1", "Playfair example 1: normalisation, digraphs and the rule used for each pair.")

    # Transposition
    h2("3.4 Columnar transposition")
    para("The letters are not changed, only their order. The text is written row by row under the key and the "
         "columns are read in the alphabetical order of the key characters (equal characters left to right). "
         "The key can be letters or digits.")
    para("**Normalisation and padding:** upper-case, letters only, and the last row is padded with X so that "
         "every column has the same length. The padding is visible after decryption.")
    rows = []
    for pt, k in (("We are discovered, flee at once", "ZEBRAS"), ("Meet me at the main gate after the exam", "4312")):
        ct = transposition.encrypt(pt, k)
        _rows, pad = transposition.make_grid(pt, k)
        rows.append([pt, k, ct, transposition.decrypt(ct, k), pad])
    table(["Plaintext", "Key", "Ciphertext", "Decrypted", "Pad X"], rows, widths=[3.6, 1.4, 4.6, 4.6, 1.2],
          caption="Columnar transposition test examples.", mono_cols=(2, 3), size=8.5)
    code("Key ZEBRAS, read order 6 3 2 4 1 5:\n" + transposition.format_grid("We are discovered, flee at once", "ZEBRAS"))
    para("**Weaknesses:** letter frequencies are exactly those of English, revealing that only the order changed; "
         "the attacker tries column counts and rearranges columns (anagramming) until common pairs appear; known "
         "plaintext reveals the key quickly.")
    figure("10_transposition_example1", "Columnar transposition example 1 with the grid and padding.")


# ---------------------------------------------------------------- DES / AES
def des_section():
    h1("4. DES", page_break=True)
    para("DES is a 64-bit block cipher with a 64-bit key, of which 56 bits are effective (one parity bit per "
         "byte), and 16 rounds. The project includes DES twice:")
    bullets(["**DES page** - message encryption with the established library pycryptodome in CBC mode, with a "
             "fresh random IV and PKCS#7 padding (1 to 8 bytes of value n are added so the length is a multiple of 8).",
             "**DES rounds page** - a course-style implementation of one block that prints the key schedule and "
             "every round. It is checked against pycryptodome on the FIPS test vector and on random blocks."])
    h2("4.1 Feistel structure")
    para("The 64-bit block passes an initial permutation IP and is split into halves L0 and R0. Each round computes")
    code("L(i) = R(i-1)\nR(i) = L(i-1) XOR f( R(i-1), K(i) )")
    para("After 16 rounds the halves are swapped and the final permutation IP^-1 is applied. Decryption uses "
         "exactly the same structure with the round keys in reverse order, so the function f never has to be "
         "inverted. The round keys K1-K16 (48 bits) come from the key schedule: PC-1 (64→56 bits), split into "
         "C and D, left rotation by 1 or 2 bits per round, and PC-2 (56→48 bits).")
    h2("4.2 The four operations of one round (worked example)")
    ct, d = des_course.encrypt_block("0123456789ABCDEF", "133457799BBCDFF1")
    r1 = d["rounds"][0]
    bs = des_course.bits_str
    para("Plaintext block `0123456789ABCDEF`, key `133457799BBCDFF1`. Values printed by the application:")
    table(["Step", "Bits", "Purpose"], [
        ["R0", bs(r1["R_in"]), "right half after IP"],
        ["1. Expansion E(R0)", bs(r1["expanded"], 6), "32→48 bits, matches the round key size"],
        ["K1", bs(r1["K"], 6), "48-bit round key"],
        ["2. XOR with K1", bs(r1["xored"], 6), "mixes in the key"],
        ["3. S-boxes", bs(r1["sbox"]), "8 S-boxes, 6→4 bits each: the only non-linear step (confusion)"],
        ["4. Permutation P", bs(r1["f"]), "spreads the bits for the next round (diffusion)"],
        ["R1 = L0 XOR f", bs(r1["R"]), "new right half"],
    ], widths=[3.3, 8.2, 5.0], mono_cols=(1,), size=8.5, caption="Round 1 of DES.")
    para(f"After 16 rounds the ciphertext is `{ct}`, identical to the library output and to the published "
         "test vector. Decrypting with the reversed round keys returns the original block.")
    figure("14_des_round1_detail", "DES round inspector: initial permutation and round 1 in detail.")
    h2("4.3 Message encryption with the library")
    para("The DES page encrypts a text message with DES-CBC and shows plaintext, padding, key, IV, ciphertext "
         "and recovered plaintext. The Wrong key test changes one key bit; the padding check fails and the "
         "original message is not recovered. Because DES-CBC has no integrity check, garbage could occasionally "
         "pass the padding check - this is exactly what AES-GCM fixes.")
    two_figures("12_des_cbc_roundtrip", "13_des_wrong_key", "DES-CBC: plaintext, ciphertext and recovered plaintext.",
                "DES with a wrong key: decryption fails.")
    h2("4.4 Why DES is no longer secure")
    bullets(["The 56-bit key is too small: 2^56 ≈ 7.2×10^16 keys. The EFF \"Deep Crack\" machine found a DES key "
             "in 56 hours in 1998; modern GPU/FPGA clusters need about a day or less.",
             "The 64-bit block is small: after about 2^32 blocks (32 GB) under one key, block collisions leak "
             "information (Sweet32 attack).",
             "NIST withdrew DES in 2005; Triple-DES is also deprecated. AES is the replacement."])


def aes_section():
    h1("5. AES and AES-GCM", page_break=True)
    h2("5.1 AES structure")
    bullets(["**Block size:** 128 bits, arranged as a 4×4 matrix of bytes called the state.",
             "**Key sizes:** 128, 192 or 256 bits, giving 10, 12 or 14 rounds.",
             "**Structure:** a substitution-permutation network (not a Feistel cipher): every round transforms "
             "the whole state."])
    table(["Operation", "What it does", "Security role"], [
        ["SubBytes", "Each byte is replaced through the S-box (multiplicative inverse in GF(2^8) + affine map).",
         "Non-linearity (confusion)"],
        ["ShiftRows", "Row r of the state is rotated left by r bytes.", "Moves bytes between columns"],
        ["MixColumns", "Each column is multiplied by a fixed matrix in GF(2^8); every output byte depends on "
                       "all four input bytes. Omitted in the last round.", "Diffusion"],
        ["AddRoundKey", "The state is XORed with the round key from the key schedule.", "Introduces the key"],
    ], widths=[2.8, 9.2, 4.5], caption="AES round operations.")
    h2("5.2 AES-GCM in the application")
    para("The AES-GCM page uses pycryptodome. Galois/Counter Mode encrypts with AES in counter mode and computes "
         "a 16-byte authentication tag (GHASH) over the ciphertext and optional associated data (AAD). The page "
         "shows plaintext, key, a 12-byte random nonce, ciphertext, tag and recovered plaintext.")
    para("**Nonce rule:** a fresh nonce is generated by the library's secure random generator for every "
         "encryption, and a NonceGuard object refuses any repeated (key, nonce) pair. Reusing a nonce with the "
         "same key would reveal P1 XOR P2 and allow tag forgery. The \"Encrypt same message twice\" button shows "
         "two different nonces and ciphertexts for the same message and key.")
    figure("16_aes_roundtrip", "AES-256-GCM: plaintext, key, nonce, ciphertext, tag and recovered plaintext.")
    h2("5.3 Failure cases")
    para("Decryption verifies the tag before releasing any plaintext. All three tests fail as required with "
         "\"MAC check failed\": a wrong key, one flipped ciphertext bit, and edited associated data.")
    two_figures("18_aes_wrong_key", "19_aes_modified_ciphertext",
                "AES-GCM decryption with an incorrect key fails.",
                "AES-GCM detects a single modified ciphertext bit.")
    h2("5.4 Key protection")
    bullets(["Generate keys only with a cryptographically secure random generator (done by the library).",
             "Never hard-code keys or store them next to the encrypted data; use a key vault, HSM/TPM or the OS "
             "key store, or wrap data keys with another key (envelope encryption, as in the hybrid demo).",
             "Restrict access, rotate keys, and wipe them from memory after use. In this application keys exist "
             "only in memory while it runs."])
    h2("5.5 AES compared with DES")
    table(["", "DES", "AES"], [
        ["Block size", "64 bits", "128 bits"],
        ["Key size", "56 effective bits (64 with parity)", "128, 192 or 256 bits"],
        ["Rounds", "16", "10 / 12 / 14"],
        ["Structure", "Feistel network", "Substitution-permutation network"],
        ["Brute force", "practical (hours to days)", "infeasible (at least 2^128 operations)"],
        ["Block collisions", "after ~2^32 blocks (Sweet32)", "after ~2^64 blocks"],
        ["Status", "withdrawn 2005, educational only", "current standard (FIPS 197), hardware support (AES-NI)"],
    ], widths=[3.2, 6.5, 6.8], caption="AES vs DES.")


# ---------------------------------------------------------------- RSA / hybrid
def rsa_section():
    h1("6. RSA and hybrid encryption", page_break=True)
    h2("6.1 Concepts")
    bullets(["**Public and private keys:** the public key (e, n) can be given to anyone and is used to encrypt; "
             "only the private key (d, n) can decrypt.",
             "**Prime numbers:** multiplying two large primes p and q is easy, but factoring n = p·q back is "
             "infeasible for 2048-bit n. RSA's security depends on this.",
             "**Modular arithmetic:** all calculations are done mod n (the remainder after division by n).",
             "**Euler's totient:** φ(n) counts the integers below n that are coprime to n; for n = p·q, "
             "φ(n) = (p-1)(q-1). Euler's theorem m^φ(n) ≡ 1 (mod n) is why decryption undoes encryption when "
             "e·d ≡ 1 (mod φ(n))."])
    h2("6.2 Small numerical example solved manually")
    r = rsa_tools.toy_rsa(61, 53, 17, 65)
    code(f"""
1. Choose primes            p = 61, q = 53
2. Modulus                  n = p*q = 61*53 = {r['n']}
3. Euler's totient          phi = (p-1)(q-1) = 60*52 = {r['phi']}
4. Public exponent          e = 17, gcd(17, 3120) = 1
5. Private exponent (extended Euclid)
       3120 = 183*17 + 9
         17 =   1*9  + 8
          9 =   1*8  + 1
       1 = 9 - 8 = 9 - (17 - 9) = 2*9 - 17
         = 2*(3120 - 183*17) - 17 = 2*3120 - 367*17
       d = -367 mod 3120 = {r['d']}
   Check: 17 * 2753 = 46801 = 15*3120 + 1   ->  e*d mod phi = 1
6. Keys                     public (17, 3233), private (2753, 3233)
7. Encrypt m = 65           c = 65^17 mod 3233
       65^2  = 4225          mod 3233 =  992
       65^4  = 992^2         mod 3233 = 1232
       65^8  = 1232^2        mod 3233 = 1547
       65^16 = 1547^2        mod 3233 =  789
       65^17 = 789 * 65 = 51285 mod 3233 = {r['c']}
8. Decrypt                  m = 2790^2753 mod 3233 = {r['m_recovered']}
""")
    para("The decryption exponent is large, so step 8 is computed with the square-and-multiply method; the "
         "application prints every step (figure below). A second example with p = 5, q = 11, e = 3, m = 7 gives "
         "n = 55, φ = 40, d = 27, c = 13 and decrypts back to 7.")
    figure("21_rsa_manual_example1", "RSA by hand: decryption by square-and-multiply recovers m = 65.")
    para("Textbook RSA without padding is deterministic and malleable, so it is only used for learning. "
         "Real RSA uses large keys and OAEP padding.")

    h2("6.3 RSA-OAEP with a library")
    para("The RSA-OAEP page generates a 2048-bit (or 3072-bit) key pair with pycryptodome (e = 65537) and "
         "encrypts with OAEP using SHA-256. OAEP adds randomness, so the same message encrypts to a different "
         "ciphertext each time (the page checks this). Only the matching private key decrypts.")
    two_figures("24_rsa_oaep_roundtrip", "26_rsa_wrong_private_key",
                "RSA-OAEP: encryption with the public key and decryption with the private key.",
                "RSA-OAEP: a different private key cannot decrypt.")
    h3("Why RSA is not suitable for large messages")
    bullets(["**Size limit:** with OAEP the message must fit in one RSA block: k - 2·hLen - 2 = 256 - 64 - 2 = "
             "190 bytes for RSA-2048 with SHA-256. The \"Message too long\" test (240 bytes) is refused.",
             "**Speed:** RSA private-key operations are roughly a thousand times slower than AES, and "
             "splitting data into 190-byte blocks would be slow and increase the size.",
             "**Solution:** hybrid encryption - RSA protects only a 32-byte AES key."])
    figure("25_rsa_too_long", "A message larger than the 190-byte OAEP limit is rejected.")

    h2("6.4 Hybrid encryption (AES-GCM + RSA-OAEP)")
    numbered(["Sender (Alice) generates a random 256-bit AES session key.",
              "Alice encrypts the message with AES-GCM → nonce, ciphertext, tag.",
              "Alice encrypts the AES key with Bob's RSA public key using OAEP → encrypted key (256 bytes).",
              "Alice sends encrypted key + nonce + ciphertext + tag.",
              "Bob decrypts the encrypted key with his RSA private key and recovers the AES key.",
              "Bob decrypts and verifies the message with AES-GCM."])
    para("The demo message is 242 bytes - more than RSA-OAEP alone can encrypt. The page shows that the "
         "recovered AES key equals the original and the message is recovered. In the failure test Eve uses her "
         "own private key: RSA-OAEP decryption fails and the AES key stays protected. Changing one bit of the "
         "ciphertext is detected by the GCM tag. TLS, PGP and S/MIME use the same principle.")
    figure("27_hybrid_workflow", "Hybrid encryption: sender and receiver steps.")
    figure("28_hybrid_wrong_private_key", "Hybrid encryption with the wrong private key fails.")


# ---------------------------------------------------------------- hashing
def hash_section():
    h1("7. SHA-256 and HMAC", page_break=True)
    h2("7.1 SHA-256")
    para("SHA-256 (Python hashlib) maps any input to a 256-bit digest (64 hex digits). It is deterministic, "
         "one-way and collision resistant, and shows the avalanche effect: changing one character changes "
         "about half of the output bits. In the figure below the message ends with \"fun\" vs \"fuN\" and the digests "
         "are completely different.")
    figure("31_sha256_avalanche", "SHA-256 avalanche effect: one character changed, about half the bits changed.")
    h3("Why hashing is not encryption")
    bullets(["Encryption is reversible with a key; a hash has no key and cannot be reversed.",
             "The digest has a fixed length whatever the input size, so information is lost.",
             "Anyone can compute a hash, so a plain hash does not hide data or prove who created it. Password "
             "storage needs salted, slow functions such as Argon2 or bcrypt, not plain SHA-256."])
    h2("7.2 HMAC-SHA256")
    para("HMAC(K, m) = H((K ⊕ opad) || H((K ⊕ ipad) || m)). Only someone who knows the secret key can create a "
         "valid tag. The receiver recomputes the tag and compares it with `hmac.compare_digest` (constant time, "
         "to avoid timing attacks).")
    bullets(["**Integrity:** the message has not been changed.",
             "**Message authentication:** the message came from someone who holds the shared key.",
             "HMAC does not hide the message and does not give non-repudiation (both sides know the key)."])
    para("The page generates and verifies a tag, then shows verification failing when the message is changed "
         "(250 → 950 EGP) and when a different key is used.")
    two_figures("33_hmac_verify_ok", "34_hmac_modified_message",
                "HMAC generated and verified successfully.", "HMAC verification fails after the message is changed.")
    figure("35_hmac_wrong_key", "HMAC verification fails with a different key.")


def otp_section():
    h1("8. One-Time Passwords (HOTP and TOTP)", page_break=True)
    para("Implemented with the pyotp library (RFC 4226 and RFC 6238): 6 digits, 30-second time step. "
         "The page shows the live code an authenticator app would display, with a countdown.")
    table(["", "HOTP (RFC 4226)", "TOTP (RFC 6238)"], [
        ["Moving factor", "event counter, +1 for each code", "time step = floor(Unix time / 30)"],
        ["Formula", "Truncate(HMAC-SHA1(secret, counter)) mod 10^6", "HOTP with counter = time step"],
        ["Code valid", "until used; the server then moves its counter past it", "for one 30-second step"],
        ["Synchronisation", "look-ahead window (3 counters)", "clock synchronisation, ±1 step allowed"],
    ], widths=[3.2, 6.6, 6.7], caption="HOTP and TOTP.")
    h3("Shared secret and time synchronisation")
    para("The shared secret is a random Base32 value created by the server at enrolment and given to the user "
         "once, normally as a QR code containing an otpauth:// URI (the page can show this URI). Anyone with the "
         "secret can generate valid codes, so it must be stored encrypted on the server. For TOTP the phone and "
         "server clocks must roughly agree; the server accepts the previous, current and next step "
         "(valid_window = 1) to tolerate small drift. All secrets in the app are random test data.")
    h3("Demonstrations")
    bullets(["**Valid code:** the current code is accepted.",
             "**Invalid code:** a guessed code is rejected.",
             "**Expired code:** a code from 90 seconds (3 steps) ago is rejected, while the code from the "
             "previous step is still accepted inside the drift window.",
             "**HOTP replay:** a code is accepted once; the same code is rejected the second time because the "
             "counter has moved on.",
             "**HOTP out of window:** a code 2 counters ahead is accepted and the server resynchronises; a code "
             "6 counters ahead is outside the look-ahead window and is rejected."])
    figure("36_totp_valid", "TOTP: valid code accepted.")
    two_figures("37_totp_invalid", "38_totp_expired", "TOTP: invalid code rejected.",
                "TOTP: expired code rejected; previous-step code accepted within the window.")
    two_figures("39_hotp_replay", "40_hotp_out_of_window", "HOTP: replayed code rejected.",
                "HOTP: look-ahead resynchronisation and out-of-window rejection.")


# ---------------------------------------------------------------- requirements
def requirements_section():
    h1("9. Application requirements", page_break=True)
    table(["Requirement (Section 5 of the brief)", "Implementation"], [
        ["Main menu to select every algorithm", "Left navigation menu with 13 algorithm screens plus Home and Threats."],
        ["Inputs for messages, keys and options", "Text boxes, key fields with Random / Generate buttons, key-size "
                                                    "drop-downs, example buttons."],
        ["Clear outputs", "Results panel with labelled values (ciphertext, recovered plaintext, hashes, tags) and "
                          "green PASS / red FAIL verification lines."],
        ["Hybrid encryption demo", "Hybrid encryption screen (Section 6.4)."],
        ["OTP verification demo", "OTP screen with TOTP and HOTP verification (Section 8)."],
        ["Invalid input and failed verification without crashing",
         "Every button runs through Page._safe(), which catches the error and shows it as a FAIL line; a "
         "global Tk error handler is a second safety net. The GUI test presses every button and enters invalid "
         "values (see the figures below)."],
        ["At least two realistic threats", "Four threats on the Threats & limits screen (Section 10)."],
    ], widths=[5.5, 11])
    two_figures("41_invalid_input_caesar", "43_invalid_input_rsa",
                "Invalid Caesar key reported without crashing.", "Invalid RSA input (p = 60 is not prime) reported.")


def threats_section():
    h1("10. Security threats and modern countermeasures")
    threats = [
        ("Threat 1 - Eavesdropping and tampering on an untrusted network",
         "A student logs in to the university portal over café Wi-Fi. An attacker runs a rogue access point "
         "(man-in-the-middle), reads the traffic and changes data in transit.",
         ["TLS 1.3 (HTTPS): hybrid encryption - ECDHE/RSA key exchange plus AES-GCM or ChaCha20-Poly1305 for "
          "the data (the idea shown on the Hybrid page).",
          "Server certificates with RSA/ECDSA signatures prevent impersonation.",
          "The AEAD tag detects any modified packet (the AES-GCM tamper test)."]),
        ("Threat 2 - Stolen password database and credential stuffing",
         "Attackers copy the users table from a web server, or reuse passwords leaked from another website.",
         ["Store passwords as salted, slow hashes (Argon2id, bcrypt, scrypt) - never plain text or fast SHA-256.",
          "Two-factor authentication with TOTP: a leaked password alone is not enough.",
          "Rate limiting and lockout on login; encrypt the TOTP secrets at rest."]),
        ("Threat 3 - Forged or modified API requests",
         "An attacker changes the amount in a payment request or a webhook between two systems.",
         ["HMAC-SHA256 over the request with a shared secret, verified in constant time, with a timestamp or "
          "nonce to stop replays (as used by AWS request signing and webhook signatures).",
          "Digital signatures when the receiver must not be able to create messages itself."]),
        ("Threat 4 - Lost or stolen laptop or backup disk",
         "A laptop containing student records is stolen.",
         ["Full-disk encryption with AES (BitLocker, FileVault) with keys protected by the TPM and a PIN.",
          "Encrypted backups using envelope (hybrid) encryption."]),
    ]
    for title, scenario, fixes in threats:
        h3(title)
        para("**Scenario:** " + scenario)
        bullets(fixes)


def decisions_section():
    h1("11. Implementation decisions", page_break=True)
    bullets([
        "**Python + Tkinter:** Tkinter is included with Python, so the application runs with three small "
        "libraries. The cryptographic code is separate from the GUI and fully unit-tested.",
        "**Classical ciphers by hand,** as required. Letters-only normalisation is used where the algorithm "
        "needs a fixed alphabet (Playfair, transposition); Caesar and Monoalphabetic keep case and punctuation.",
        "**Columnar transposition with X padding** (a full rectangle) rather than an irregular grid, because it "
        "makes the padding rule easy to show and explain.",
        "**Two DES implementations:** pycryptodome for real messages (an established library, as the brief "
        "allows) and a course-style version only to display the rounds. The course version is verified against "
        "the library on 100 random blocks and the FIPS test vector.",
        "**DES-CBC with a random IV and PKCS#7** instead of ECB, so equal blocks do not give equal ciphertext.",
        "**AES-GCM** (authenticated encryption) as required, 12-byte random nonces, 16-byte tags, and a "
        "nonce-reuse guard that stores only a SHA-256 fingerprint of key||nonce.",
        "**RSA-OAEP with SHA-256** and a 2048-bit minimum key size; smaller keys are refused.",
        "**Constant-time comparison** (hmac.compare_digest) for HMAC verification.",
        "**pyotp** for HOTP/TOTP; valid_window = 1 for TOTP and a 3-counter look-ahead for HOTP.",
        "**No secrets in the code:** all keys, IVs, nonces and OTP secrets are generated at runtime by the OS "
        "secure random generator (`get_random_bytes`, `secrets`). Fixed values appear only for published test "
        "vectors (e.g. the RFC 4226 test secret).",
    ])


def testing_section():
    h1("12. Testing")
    para("Testing was done at three levels. The results below come from actually running the commands; the "
         "full outputs are saved in docs/test_results.txt and docs/selftest_results.txt.")
    table(["Test file", "What is tested"], [
        ["tests/test_classical.py", "At least two examples per classical cipher, textbook vectors (Playfair "
                                    "PLAYFAIR EXAMPLE and MONARCHY, transposition ZEBRAS), invalid keys and inputs"],
        ["tests/test_symmetric.py", "DES FIPS vector and round-1 values, course DES = library on 100 random "
                                    "blocks, DES-CBC round trip/wrong key; AES-GCM for 128/192/256 bits, wrong key, "
                                    "modified ciphertext/tag/AAD, fresh nonces, nonce reuse refused"],
        ["tests/test_asymmetric.py", "Toy RSA examples, invalid parameters, OAEP round trip and randomisation, "
                                     "190-byte limit, wrong private key, hybrid with 1 B / 500 B / 100 kB, "
                                     "wrong key, tampering"],
        ["tests/test_auth.py", "SHA-256 FIPS vectors, avalanche, HMAC RFC 4231, HOTP RFC 4226 (10 vectors), "
                               "TOTP RFC 6238, valid/invalid/expired codes, replay and look-ahead"],
        ["tests/test_gui.py", "Opens every screen, presses every button, enters invalid inputs; verifies that no "
                              "exception escapes"],
    ], widths=[4.3, 12.2], mono_cols=(0,))
    para("**Result:** `python -m pytest -v` → **101 passed**. `python main.py --selftest` → **19/19 checks passed** "
         "(also available from the Home screen, Figure 1).")
    h3("Problems found and fixed during testing")
    bullets(["The installed pyotp version requires the HOTP counter as a keyword argument "
             "(`verify(code, counter=n)`); the test suite caught the error and the call was fixed.",
             "The first version of the frequency-analysis table paired letters by rank, which was misleading when "
             "letters had equal counts; it now shows the real plaintext letter behind each ciphertext letter.",
             "The GUI test confirmed that the Decrypt buttons correctly reject plaintext that is not valid "
             "ciphertext (odd length for Playfair, wrong length for transposition) with an error message instead "
             "of a crash."])


def limitations_section():
    h1("13. Limitations")
    bullets(["The application is educational only and is not a production security system. Classical ciphers "
             "and DES are broken and must not protect real data.",
             "Keys exist only in memory while the program runs; there is no secure key storage, key rotation or "
             "user authentication.",
             "RSA key pairs are generated on the spot without certificates, so there is no way to prove which "
             "public key belongs to whom (needed against man-in-the-middle attacks).",
             "The OTP screen keeps the shared secret visible so it can be explained; a real server never shows it "
             "again after enrolment.",
             "The step-by-step DES is written for clarity, not speed or side-channel resistance.",
             "Classical ciphers support the English alphabet only (A-Z)."])


def ai_declaration():
    h1("Appendix A. AI-use declaration", page_break=True)
    para("Completed honestly as required by the course brief. Items marked \"team to complete\" must be filled "
         "in and signed by the team members themselves.", italic=True, size=10)
    table(["Declaration item", "Team response"], [
        ["Did you use any LLM or AI tool? (Yes/No)", "Yes"],
        ["If yes, list the tools used.", "Claude (Anthropic), model Claude Opus 5.5, used through Claude Code "
                                         "in Visual Studio Code."],
        ["Did an AI tool generate any code or project content? (Yes/No)",
         "Yes. The team states that the instructor permitted AI generation for this project. Claude generated "
         "the source code, tests, screenshot script, README and the draft of this report."],
        ["Did the team review, understand, test, and modify AI-generated material? (Yes/No)",
         "________ (team to complete)"],
    ], widths=[7.5, 9])
    h2("Detailed record of AI assistance")
    hist = "Full transcript: docs/AI_chat_history.md"
    table(["No.", "LLM / AI tool", "How was it used?", "Relevant chat history"], [
        ["1", "Claude (Claude Code)", "Read the project brief (PDF) and summarised the requirements.", hist],
        ["2", "Claude (Claude Code)", "Designed the architecture and wrote the source code: classical ciphers, "
                                      "DES (library and step-by-step), AES-GCM, RSA, hybrid, SHA-256/HMAC, OTP, "
                                      "Tkinter GUI.", "same transcript"],
        ["3", "Claude (Claude Code)", "Wrote the pytest suite and self-test, ran them, and fixed the problems "
                                      "found (Section 12).", "same transcript"],
        ["4", "Claude (Claude Code)", "Wrote tools/capture_screenshots.py, which takes the screenshots from the "
                                      "real running application.", "same transcript"],
        ["5", "Claude (Claude Code)", "Drafted this report, the README, the requirements checklist (Appendix C) "
                                      "and a study guide for the live demonstration.", "same transcript"],
        ["6", "Claude (Claude Code)", "Exported the conversation transcript and packaged the submission.",
         "same transcript"],
    ], widths=[1.0, 3.2, 7.8, 4.5], size=9)
    h2("Student declaration")
    para("We confirm that the information above is accurate, that all AI assistance has been disclosed, and "
         "that we understand and take responsibility for the submitted work.")
    table(["Student name", "Student ID", "Signature", "Date"],
          [[n, i, "", ""] for n, i in TEAM], widths=[5.5, 3.2, 4.3, 3.5], size=10)


def appendix_screens():
    h1("Appendix B. Screenshot index", page_break=True)
    para("All screenshots were taken from the running application by tools/capture_screenshots.py, which "
         "presses the real buttons; none were edited. All 45 images are in docs/screenshots/.")
    names = sorted(p.stem for p in SHOTS.glob("*.png"))
    rows = [[n.split("_", 1)[0], n.split("_", 1)[1].replace("_", " ")] for n in names]
    table(["No.", "Screen / case"], rows, widths=[1.5, 15], size=9)


def appendix_checklist():
    h1("Appendix C. Requirements checklist")
    para("Every requirement of the course brief and where it is met. \"Fig.\" refers to files in "
         "docs/screenshots/.", italic=True, size=10)
    ok = "Done"
    rows = [
        # 1. overview / 2. stages
        ["1", "Standalone application, not a collection of scripts", ok, "One Tkinter app, main.py; Section 2"],
        ["2", "Stages 1-5 all implemented", ok, "Section 1; menu groups"],
        # 4.1
        ["4.1", "Caesar, Monoalphabetic, Playfair, transposition written manually", ok, "cryptolab/classical/"],
        ["4.1", "Plaintext + key -> ciphertext -> decrypt", ok, "Sections 3.1-3.4; Fig. 02-11"],
        ["4.1", "Explain padding / text normalisation", ok, "Sections 3.1-3.4"],
        ["4.1", "At least two examples per cipher", ok, "Tables 2-5; Example 1/2 buttons; tests"],
        ["4.1", "Explain weaknesses", ok, "Sections 3.1-3.4; Fig. 04, 07"],
        # 4.2
        ["4.2", "DES with course implementation or library", ok, "des_lib.py + des_course.py"],
        ["4.2", "Feistel structure; expansion, XOR, substitution, permutation", ok, "Sections 4.1-4.2; Fig. 14-15"],
        ["4.2", "Plaintext, ciphertext, recovered plaintext", ok, "Fig. 12"],
        ["4.2", "Why DES is no longer secure", ok, "Section 4.4"],
        # 4.3
        ["4.3", "128-bit block, key sizes, SubBytes/ShiftRows/MixColumns/AddRoundKey", ok, "Section 5.1"],
        ["4.3", "AES-GCM with a library; plaintext, ciphertext, recovered", ok, "aes_gcm.py; Fig. 16"],
        ["4.3", "Decryption fails with wrong key / modified ciphertext", ok, "Section 5.3; Fig. 18-20"],
        ["4.3", "Explain key protection", ok, "Section 5.4"],
        ["4.3", "Compare AES and DES", ok, "Section 5.5"],
        # 4.4
        ["4.4", "Public/private keys, primes, modular arithmetic, Euler's totient", ok, "Section 6.1"],
        ["4.4", "One small numerical example solved manually", ok, "Section 6.2; Fig. 21-22"],
        ["4.4", "RSA key pair + RSA-OAEP with a library", ok, "rsa_tools.py; Fig. 23-24"],
        ["4.4", "Why RSA is not suitable for large messages", ok, "Section 6.3; Fig. 25"],
        ["4.4", "AES-GCM data + RSA-OAEP key, recover and decrypt", ok, "hybrid.py; Section 6.4; Fig. 27"],
        ["4.4", "Failure with the wrong private key", ok, "Fig. 26, 28"],
        # 4.5
        ["4.5", "SHA-256 digest and effect of a small change", ok, "Section 7.1; Fig. 30-31"],
        ["4.5", "Why hashing is not encryption", ok, "Section 7.1"],
        ["4.5", "HMAC generate/verify; failure after changing message or key", ok, "Section 7.2; Fig. 32-35"],
        ["4.5", "Explain integrity and message authentication", ok, "Section 7.2"],
        # 4.6
        ["4.6", "Explain HOTP and TOTP; generation and verification with a library", ok, "otp.py (pyotp); Section 8"],
        ["4.6", "Valid, invalid and expired / out-of-window codes", ok, "Fig. 36-40"],
        ["4.6", "Shared secret and time synchronisation", ok, "Section 8"],
        # 5
        ["5", "Main menu to select every algorithm (GUI recommended)", ok, "Left menu; Fig. 01"],
        ["5", "Inputs for messages, keys, options; clear outputs", ok, "Every screen; Section 9"],
        ["5", "Hybrid and OTP demonstrations inside the app", ok, "Hybrid and OTP screens"],
        ["5", "Invalid input / failed verification without crashing", ok, "Page._safe(); tests/test_gui.py; Fig. 41-43"],
        ["5", "At least two realistic threats and modern techniques", ok, "Section 10 (four threats); Fig. 45"],
        # 6
        ["6", "Established libraries; library-generated keys and nonces", ok, "Section 11"],
        ["6", "Never reuse an AES-GCM nonce with the same key", ok, "Fresh nonce + NonceGuard; test"],
        ["6", "No real keys, passwords or OTP secrets in code or report", ok, "Random test data only; RFC test vectors"],
        ["6", "Classical ciphers and DES marked educational only", ok, "App sidebar, README, Section 13"],
        # 7
        ["7", "Complete source code and run instructions", ok, "README.md; Section 2.1"],
        ["7", "Working demonstrations of all algorithms and hybrid workflow", ok, "Application; self-test 19/19"],
        ["7", "Report: algorithms, security analysis, decisions, limitations", ok, "This report"],
        ["7", "Screenshots / test results of successes and failures", ok,
         "docs/screenshots (45), docs/test_results.txt (101 passed)"],
        ["7", "Live demonstration by all team members", "Team",
         "Suggested split and questions in docs/DEMO_GUIDE_AR.md"],
        ["7", "Completed AI-use declaration", "Team signs",
         "Appendix A; transcript in docs/AI_chat_history.md"],
    ]
    table(["Brief §", "Requirement", "Status", "Where"], rows, widths=[1.4, 7.6, 1.6, 5.9], size=8.5)


def main():
    setup()
    cover()
    intro()
    app_overview()
    classical()
    des_section()
    aes_section()
    rsa_section()
    hash_section()
    otp_section()
    requirements_section()
    threats_section()
    decisions_section()
    testing_section()
    limitations_section()
    ai_declaration()
    appendix_screens()
    appendix_checklist()
    doc.save(OUT)
    print("saved", OUT, "figures:", _fig[0], "tables:", _tab[0])


if __name__ == "__main__":
    main()
