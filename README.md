# CryptoLab – Cryptographic Demonstration Application

Course project for **Security of Information Systems**.

A desktop application (Python + Tkinter) that lets users try classical and modern
cryptographic algorithms and see every intermediate result, including the cases
that are supposed to fail (wrong key, tampered data, expired one-time password).

**Team**

| Name | Student ID |
|---|---|
| Mahmoud Mohamed Hamdy | 224101560 |
| Youssef Mahmoud Salah | 224101567 |
| Mohamed Ibrahim Radwan | 224101610 |

---

## 1. Requirements

* Windows, macOS or Linux
* Python **3.10 or newer** with Tkinter (included in the python.org installer)
* Libraries (see `requirements.txt`): `pycryptodome`, `pyotp`, `pytest`

## 2. Install

```bash
# from the project folder
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

On Windows, if `python` is not found, use `py` instead.

## 3. Run

**Windows, easiest:** double-click `run.bat` (on the first run it creates `.venv` and installs the
libraries). From a terminal: `run.bat` or `run.bat --selftest` (in PowerShell: `.\run.bat`).

If you see *"Python was not found"* when typing `python`, Windows only has the `py` launcher on the
PATH. Either activate the environment first (`.venv\Scripts\activate`) or call it directly:
`.venv\Scripts\python.exe main.py`.

With the environment activated:

```bash
python main.py              # open the application
python main.py --selftest   # quick check against official test vectors (terminal)
python -m pytest -v         # full test suite (101 tests)
```

## 4. What the application contains

| Menu | Algorithm | Implementation |
|---|---|---|
| Caesar | shift cipher + brute-force attack | manual |
| Monoalphabetic | substitution + frequency analysis | manual |
| Playfair | 5×5 matrix, digraph rules, X/Q fillers | manual |
| Transposition | columnar transposition, X padding | manual |
| DES | DES-CBC, random IV, PKCS#7 padding | pycryptodome |
| DES rounds | key schedule, IP, Feistel round (E, XOR, S-box, P), 16 rounds | course-style manual, checked against pycryptodome |
| AES-GCM | AES-128/192/256-GCM, AAD, wrong key / tamper tests | pycryptodome |
| RSA by hand | primes, φ(n), extended Euclid, square-and-multiply | manual (toy numbers) |
| RSA-OAEP | 2048/3072-bit keys, OAEP-SHA256, size limit, wrong key | pycryptodome |
| Hybrid encryption | AES-256-GCM data + RSA-OAEP wrapped key | pycryptodome |
| SHA-256 | digest + avalanche effect | hashlib |
| HMAC | HMAC-SHA256 generate / verify / failure tests | hmac |
| OTP | TOTP (valid, invalid, expired) and HOTP (replay, look-ahead) | pyotp |
| Threats & limits | four realistic threats and their modern countermeasures | text |

Every screen has a **Demo** tab and a **Theory & weaknesses** tab.
Invalid input never crashes the program: errors appear as red `FAIL` lines.

## 5. Project structure

```
main.py                     entry point
cryptolab/
  classical/                Caesar, Monoalphabetic, Playfair, Transposition (no libraries)
  modern/
    des_course.py           step-by-step DES for one block (shows the rounds)
    des_lib.py              DES-CBC with pycryptodome
    aes_gcm.py              AES-GCM + nonce-reuse guard
    rsa_tools.py            toy RSA calculator + RSA-OAEP
    hybrid.py               AES-GCM + RSA-OAEP
    hashing.py              SHA-256, HMAC-SHA256
    otp.py                  HOTP / TOTP (pyotp)
  gui/                      Tkinter screens (one file per algorithm group)
  content.py                theory text shown in the app
  selftest.py               19 checks against published test vectors
tests/                      pytest suite (101 tests incl. GUI test)
tools/capture_screenshots.py  takes the report screenshots from the running app (Windows)
tools/build_report.py         builds docs/CryptoLab_Report.docx from the code and screenshots
docs/
  CryptoLab_Report.docx / .pdf  project report (incl. AI-use declaration and requirements checklist)
  screenshots/                  45 screenshots of the running application
  test_results.txt              pytest output (101 passed)
  selftest_results.txt          self-test output (19/19)
  AI_chat_history.md            transcript of the AI-assisted session (for the AI-use declaration)
  DEMO_GUIDE_AR.md              study guide for the live demonstration (Arabic)
```

The two scripts in `tools/` need extra libraries: `pip install -r requirements-tools.txt`.

## 6. Security notes

* Modern algorithms use established libraries only; keys, IVs and nonces come from the
  OS secure random generator.
* A new 12-byte nonce is generated for every AES-GCM encryption, and a guard refuses a
  repeated (key, nonce) pair.
* No real keys, passwords or OTP secrets are stored anywhere – all values are random test data.
* Classical ciphers and DES are **educational only**. This is not a production security system.
