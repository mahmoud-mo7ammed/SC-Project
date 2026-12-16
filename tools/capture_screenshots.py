"""Capture real screenshots of the running application for the report.

Every image is taken from the actual app window after pressing the real
buttons - nothing is drawn or edited. Run from the project folder:

    .venv\\Scripts\\python.exe tools\\capture_screenshots.py

Images are saved to docs/screenshots/.
"""

import ctypes
import sys
import time
from pathlib import Path

from PIL import ImageGrab

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from cryptolab.gui.app import CryptoLabApp  # noqa: E402

OUT = ROOT / "docs" / "screenshots"


def scroll_to(page, text):
    """Scroll the output panel so `text` is near the top."""
    idx = page.out.text.search(text, "1.0")
    if idx:
        page.out.text.yview(idx)


def set_text(page, widget_name, value):
    page.set_text(getattr(page, widget_name), value)


SCENARIOS = [
    # (file name, page key, action(page))
    ("01_home_selftest", "home", lambda p: p.run_selftest()),
    ("02_caesar_example1", "caesar", lambda p: p.example(0)),
    ("03_caesar_example2", "caesar", lambda p: p.example(1)),
    ("04_caesar_bruteforce", "caesar", lambda p: (p.example(0), p.brute_force())),
    ("05_mono_example1", "mono", lambda p: p.example(0)),
    ("06_mono_example2", "mono", lambda p: p.example(1)),
    ("07_mono_frequency", "mono", lambda p: (p.example(1), p.frequency())),
    ("08_playfair_example1", "playfair", lambda p: (p.example(0), scroll_to(p, "Normalisation"))),
    ("09_playfair_example2", "playfair", lambda p: (p.example(1), scroll_to(p, "Normalisation"))),
    ("10_transposition_example1", "transposition", lambda p: p.example(0)),
    ("11_transposition_example2", "transposition", lambda p: p.example(1)),
    ("12_des_cbc_roundtrip", "des", lambda p: p.round_trip()),
    ("13_des_wrong_key", "des", lambda p: p.wrong_key()),
    ("14_des_round1_detail", "des_rounds", lambda p: (p.run(), scroll_to(p, "Initial permutation"))),
    ("15_des_rounds_result", "des_rounds", lambda p: (p.run(), scroll_to(p, "All 16 rounds"))),
    ("16_aes_roundtrip", "aes", lambda p: p.round_trip()),
    ("17_aes_two_encryptions", "aes", lambda p: p.twice()),
    ("18_aes_wrong_key", "aes", lambda p: p.wrong_key()),
    ("19_aes_modified_ciphertext", "aes", lambda p: p.tamper()),
    ("20_aes_modified_aad", "aes", lambda p: p.tamper_aad()),
    ("21_rsa_manual_example1", "rsa_toy", lambda p: p.example(0)),
    ("22_rsa_manual_example2", "rsa_toy", lambda p: p.example(1)),
    ("23_rsa_keypair", "rsa_oaep", lambda p: p.generate()),
    ("24_rsa_oaep_roundtrip", "rsa_oaep", lambda p: p.round_trip()),
    ("25_rsa_too_long", "rsa_oaep", lambda p: p.too_long()),
    ("26_rsa_wrong_private_key", "rsa_oaep", lambda p: p.wrong_key()),
    ("27_hybrid_workflow", "hybrid", lambda p: p.run()),
    ("28_hybrid_wrong_private_key", "hybrid", lambda p: p.wrong_key()),
    ("29_hybrid_modified_ciphertext", "hybrid", lambda p: p.tamper()),
    ("30_sha256_hash", "sha", lambda p: p.hash()),
    ("31_sha256_avalanche", "sha", lambda p: p.avalanche()),
    ("32_hmac_generate", "hmac", lambda p: p.generate()),
    ("33_hmac_verify_ok", "hmac", lambda p: (p.generate(), p.verify())),
    ("34_hmac_modified_message", "hmac", lambda p: p.tamper_message()),
    ("35_hmac_wrong_key", "hmac", lambda p: p.wrong_key()),
    ("36_totp_valid", "otp", lambda p: p.valid_test()),
    ("37_totp_invalid", "otp", lambda p: p.invalid_test()),
    ("38_totp_expired", "otp", lambda p: p.expired_test()),
    ("39_hotp_replay", "otp", lambda p: (p.counter.set("0"), p.hotp_replay())),
    ("40_hotp_out_of_window", "otp", lambda p: p.hotp_resync()),
    ("41_invalid_input_caesar", "caesar", lambda p: (p.out.clear(), p.key.set("abc"), p._safe(p.round_trip)())),
    ("42_invalid_input_aes_key", "aes", lambda p: (p.out.clear(), p.key.set("1234"), p._safe(p.round_trip)())),
    ("43_invalid_input_rsa", "rsa_toy", lambda p: (p.out.clear(), p.p.set("60"), p._safe(p.solve)())),
    ("44_theory_tab_aes", "aes", lambda p: p.notebook.select(1)),
    ("45_threats", "threats", lambda p: None),
]


def main():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001
        pass
    OUT.mkdir(parents=True, exist_ok=True)
    app = CryptoLabApp()
    app.geometry("1360x990+10+10")
    app.attributes("-topmost", True)
    app.update()
    time.sleep(0.5)
    hwnd = int(app.wm_frame(), 16)

    only = set(sys.argv[1:])
    for name, key, action in SCENARIOS:
        if only and name not in only:
            continue
        page = app.show(key)
        if hasattr(page, "notebook"):
            page.notebook.select(0)
        action(page)
        app.update()
        time.sleep(0.35)
        app.update()
        img = ImageGrab.grab(window=hwnd)
        img.save(OUT / f"{name}.png")
        print("saved", name, img.size)
    app.destroy()


if __name__ == "__main__":
    main()
