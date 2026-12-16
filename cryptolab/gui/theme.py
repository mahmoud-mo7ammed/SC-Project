"""Colours, fonts and ttk styles used by the whole interface."""

from tkinter import ttk

BG = "#F3F5F9"
CARD = "#FFFFFF"
BORDER = "#DDE2EA"
TEXT = "#1F2937"
MUTED = "#6B7280"
ACCENT = "#2563EB"
ACCENT_DARK = "#1D4ED8"
OK = "#15803D"
OK_BG = "#E8F6EC"
BAD = "#B91C1C"
BAD_BG = "#FDECEC"
OUT_BG = "#F8FAFC"

SIDEBAR = "#0F1B2D"
SIDEBAR_TEXT = "#C7D2E0"
SIDEBAR_MUTED = "#6F819B"
SIDEBAR_HOVER = "#1A2A42"
SIDEBAR_ACTIVE = "#2563EB"

FONT = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI Semibold", 10)
FONT_SMALL = ("Segoe UI", 9)
FONT_TITLE = ("Segoe UI Semibold", 18)
FONT_SUB = ("Segoe UI", 10)
FONT_H = ("Segoe UI Semibold", 11)
MONO = ("Consolas", 10)
MONO_BOLD = ("Consolas", 10, "bold")
FONT_CODE_BIG = ("Consolas", 26, "bold")


def apply(root) -> None:
    style = ttk.Style(root)
    style.theme_use("clam")
    root.configure(bg=BG)
    # Note: do not use root.option_add("*Font", ...) - it overrides the ttk style fonts.
    root.option_add("*TCombobox*Listbox.font", FONT)

    style.configure(".", background=BG, foreground=TEXT, font=FONT)
    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=CARD)
    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("Card.TLabel", background=CARD, foreground=TEXT)
    style.configure("Field.TLabel", background=CARD, foreground=TEXT, font=FONT_BOLD)
    style.configure("Hint.TLabel", background=CARD, foreground=MUTED, font=FONT_SMALL)
    style.configure("Title.TLabel", background=BG, foreground=TEXT, font=FONT_TITLE)
    style.configure("Sub.TLabel", background=BG, foreground=MUTED, font=FONT_SUB)
    style.configure("Section.TLabel", background=CARD, foreground=ACCENT, font=FONT_H)

    style.configure("TEntry", fieldbackground="#FFFFFF", bordercolor=BORDER,
                    lightcolor=BORDER, darkcolor=BORDER, padding=5)
    style.map("TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)])
    style.configure("TCombobox", fieldbackground="#FFFFFF", bordercolor=BORDER, padding=4,
                    lightcolor=BORDER, darkcolor=BORDER, arrowsize=14)

    style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 4, 0, 0))
    style.configure("TNotebook.Tab", background="#E6EAF0", foreground=MUTED,
                    padding=(16, 7), borderwidth=0, font=FONT_BOLD)
    style.map("TNotebook.Tab", background=[("selected", CARD)], foreground=[("selected", ACCENT)],
              padding=[("selected", (16, 7))], expand=[("selected", (0, 0, 0, 0))])

    common = dict(padding=(14, 7), borderwidth=1, focusthickness=0, font=FONT_BOLD)
    style.configure("Primary.TButton", background=ACCENT, foreground="#FFFFFF",
                    bordercolor=ACCENT, lightcolor=ACCENT, darkcolor=ACCENT, **common)
    style.map("Primary.TButton",
              background=[("pressed", ACCENT_DARK), ("active", ACCENT_DARK)],
              bordercolor=[("active", ACCENT_DARK)], lightcolor=[("active", ACCENT_DARK)],
              darkcolor=[("active", ACCENT_DARK)])
    style.configure("Secondary.TButton", background="#FFFFFF", foreground=TEXT,
                    bordercolor=BORDER, lightcolor="#FFFFFF", darkcolor="#FFFFFF", **common)
    style.map("Secondary.TButton", background=[("active", "#EEF2F8")])
    style.configure("Danger.TButton", background=BAD_BG, foreground=BAD,
                    bordercolor="#F3C4C4", lightcolor=BAD_BG, darkcolor=BAD_BG, **common)
    style.map("Danger.TButton", background=[("active", "#FADADA")])
    style.configure("Small.TButton", background="#FFFFFF", foreground=ACCENT,
                    bordercolor=BORDER, lightcolor="#FFFFFF", darkcolor="#FFFFFF",
                    padding=(10, 4), font=FONT_SMALL, width=0)
    style.map("Small.TButton", background=[("active", "#EEF2F8")])

    style.configure("Vertical.TScrollbar", background="#E6EAF0", troughcolor=OUT_BG,
                    bordercolor=OUT_BG, arrowcolor=MUTED, lightcolor="#E6EAF0", darkcolor="#E6EAF0")
