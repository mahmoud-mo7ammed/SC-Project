"""Home screen and the security threats screen."""

import tkinter as tk
from tkinter import ttk

from .. import content, selftest
from . import theme as T
from .base import Page, fill_theory, make_theory_text


class HomePage(Page):
    KEY = "home"
    TITLE = "CryptoLab"
    SUBTITLE = "Cryptographic Demonstration Application  -  Security of Information Systems course project"
    THEORY_KEY = "home"
    OUTPUT_HEIGHT = 10

    CARDS = [
        ("Classical ciphers", "Caesar, Monoalphabetic, Playfair, Transposition",
         ["caesar", "mono", "playfair", "transposition"]),
        ("Symmetric block ciphers", "DES (CBC + round inspector), AES-GCM", ["des", "des_rounds", "aes"]),
        ("Public-key cryptography", "RSA by hand, RSA-OAEP, hybrid encryption", ["rsa_toy", "rsa_oaep", "hybrid"]),
        ("Hashing & authentication", "SHA-256, HMAC, HOTP / TOTP", ["sha", "hmac", "otp"]),
    ]

    def build(self):
        self.notebook.tab(0, text="Overview")
        intro = ("Choose an algorithm from the menu on the left. Every screen has a Demo tab "
                 "(inputs, buttons, results) and a Theory & weaknesses tab. Red FAIL lines in a "
                 "test are expected when the demo shows a wrong key, tampered data or an expired code.")
        ttk.Label(self.form, text=intro, style="Card.TLabel", wraplength=900, justify="left").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        grid = ttk.Frame(self.form, style="Card.TFrame")
        grid.grid(row=1, column=0, columnspan=2, sticky="ew")
        for i, (title, desc, keys) in enumerate(self.CARDS):
            card = tk.Frame(grid, bg=T.OUT_BG, highlightthickness=1, highlightbackground=T.BORDER,
                            padx=14, pady=10)
            card.grid(row=i // 2, column=i % 2, sticky="nsew", padx=(0, 10), pady=(0, 10))
            grid.columnconfigure(i % 2, weight=1)
            tk.Label(card, text=title, font=T.FONT_H, fg=T.TEXT, bg=T.OUT_BG).pack(anchor="w")
            tk.Label(card, text=desc, font=T.FONT_SMALL, fg=T.MUTED, bg=T.OUT_BG).pack(anchor="w", pady=(0, 6))
            row = tk.Frame(card, bg=T.OUT_BG)
            row.pack(anchor="w")
            for key in keys:
                ttk.Button(row, text=self.app.page_label(key), style="Small.TButton",
                           command=lambda k=key: self.app.show(k)).pack(side="left", padx=(0, 6))
        self.add_button("Run self-test (published test vectors)", self.run_selftest)
        self.add_button("Security threats", lambda: self.app.show("threats"), "secondary")
        self.out.line("Press 'Run self-test' to check every algorithm against official test vectors.", "dim")

    def run_selftest(self):
        o = self.out
        o.clear()
        o.h("Self-test")
        results = selftest.run()
        for name, passed, detail in results:
            o.check(passed, name + (f"  ({detail})" if detail else ""))
        good = sum(p for _, p, _ in results)
        o.kv("Result", f"{good}/{len(results)} checks passed", strong=True)


class ThreatsPage(ttk.Frame):
    """Text-only page: realistic threats and the modern techniques that address them."""

    KEY = "threats"
    TITLE = "Security threats & limitations"

    def __init__(self, parent, app):
        super().__init__(parent, style="TFrame", padding=(26, 18, 26, 18))
        ttk.Label(self, text=self.TITLE, style="Title.TLabel").pack(anchor="w")
        ttk.Label(self, text="Realistic threats and which modern techniques address them",
                  style="Sub.TLabel").pack(anchor="w", pady=(2, 10))
        holder = ttk.Frame(self, style="Card.TFrame", padding=4)
        holder.pack(fill="both", expand=True)
        fill_theory(make_theory_text(holder), content.THEORY["threats"])

    def on_show(self):
        pass
