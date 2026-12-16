"""Main window: navigation sidebar + page area."""

import tkinter as tk
from tkinter import ttk

from . import theme as T
from .pages_asymmetric import HybridPage, RsaOaepPage, RsaToyPage
from .pages_auth import HmacPage, OtpPage, ShaPage
from .pages_classical import CaesarPage, MonoPage, PlayfairPage, TranspositionPage
from .pages_info import HomePage, ThreatsPage
from .pages_symmetric import AesPage, DesPage, DesRoundsPage

# (section title, [(page key, menu label, page class)])
NAVIGATION = [
    ("", [("home", "Home", HomePage)]),
    ("CLASSICAL", [("caesar", "Caesar", CaesarPage),
                   ("mono", "Monoalphabetic", MonoPage),
                   ("playfair", "Playfair", PlayfairPage),
                   ("transposition", "Transposition", TranspositionPage)]),
    ("SYMMETRIC", [("des", "DES", DesPage),
                   ("des_rounds", "DES rounds", DesRoundsPage),
                   ("aes", "AES-GCM", AesPage)]),
    ("ASYMMETRIC", [("rsa_toy", "RSA by hand", RsaToyPage),
                    ("rsa_oaep", "RSA-OAEP", RsaOaepPage),
                    ("hybrid", "Hybrid encryption", HybridPage)]),
    ("HASH & AUTH", [("sha", "SHA-256", ShaPage),
                     ("hmac", "HMAC", HmacPage),
                     ("otp", "OTP (HOTP/TOTP)", OtpPage)]),
    ("SECURITY", [("threats", "Threats & limits", ThreatsPage)]),
]


class CryptoLabApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("CryptoLab - Cryptographic Demonstration Application")
        self.geometry("1280x820")
        self.minsize(1040, 660)
        T.apply(self)
        self.report_callback_exception = self._unexpected_error

        self._classes = {key: (label, cls) for _, items in NAVIGATION for key, label, cls in items}
        self._pages: dict[str, tk.Widget] = {}
        self._nav: dict[str, tk.Label] = {}
        self.current = None

        self._build_sidebar()
        self.area = ttk.Frame(self, style="TFrame")
        self.area.pack(side="left", fill="both", expand=True)
        self.show("home")

    # -- sidebar -------------------------------------------------------------
    def _build_sidebar(self):
        side = tk.Frame(self, bg=T.SIDEBAR, width=230)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, text="CryptoLab", font=("Segoe UI Semibold", 16), fg="#FFFFFF",
                 bg=T.SIDEBAR).pack(anchor="w", padx=20, pady=(20, 0))
        tk.Label(side, text="Cryptography demos", font=T.FONT_SMALL, fg=T.SIDEBAR_MUTED,
                 bg=T.SIDEBAR).pack(anchor="w", padx=20, pady=(0, 12))
        for section, items in NAVIGATION:
            if section:
                tk.Label(side, text=section, font=("Segoe UI Semibold", 8), fg=T.SIDEBAR_MUTED,
                         bg=T.SIDEBAR).pack(anchor="w", padx=20, pady=(10, 2))
            for key, label, _cls in items:
                item = tk.Label(side, text=label, font=T.FONT, fg=T.SIDEBAR_TEXT, bg=T.SIDEBAR,
                                anchor="w", padx=16, pady=5, cursor="hand2")
                item.pack(fill="x", padx=8, pady=1)
                item.bind("<Button-1>", lambda _e, k=key: self.show(k))
                item.bind("<Enter>", lambda _e, k=key: self._hover(k, True))
                item.bind("<Leave>", lambda _e, k=key: self._hover(k, False))
                self._nav[key] = item
        tk.Label(side, text="Educational use only", font=T.FONT_SMALL, fg=T.SIDEBAR_MUTED,
                 bg=T.SIDEBAR).pack(side="bottom", anchor="w", padx=20, pady=14)

    def _hover(self, key, inside):
        if key != self.current:
            self._nav[key].configure(bg=T.SIDEBAR_HOVER if inside else T.SIDEBAR)

    def page_label(self, key):
        return self._classes[key][0]

    # -- navigation ----------------------------------------------------------
    def show(self, key):
        """Show a page (created the first time it is opened) and return it."""
        if key not in self._pages:
            self._pages[key] = self._classes[key][1](self.area, self)
        if self.current is not None:
            self._pages[self.current].pack_forget()
            self._nav[self.current].configure(bg=T.SIDEBAR, fg=T.SIDEBAR_TEXT)
        page = self._pages[key]
        page.pack(fill="both", expand=True)
        self._nav[key].configure(bg=T.SIDEBAR_ACTIVE, fg="#FFFFFF")
        self.current = key
        page.on_show()
        return page

    def _unexpected_error(self, exc, value, _tb):
        """Last safety net: show the error instead of crashing."""
        from tkinter import messagebox
        messagebox.showerror("Unexpected error", f"{exc.__name__}: {value}")


def main():
    try:  # sharp text on high-DPI Windows screens
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001 - not Windows, or older Windows
        pass
    CryptoLabApp().mainloop()
