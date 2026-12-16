"""Base class for every screen, plus the output panel and the theory viewer.

Every page has the same shape:
    title + subtitle
    [ Demo ] [ Theory & weaknesses ] tabs
    Demo tab = input form, action buttons, output panel.

All button actions go through Page._safe(), so a bad input or a failed
verification is shown in red in the output panel instead of crashing the app.
"""

import tkinter as tk
from tkinter import ttk

from .. import content
from . import theme as T


class OutputPanel(ttk.Frame):
    """Read-only, coloured text area used to show results."""

    LABEL_WIDTH = 24

    def __init__(self, parent):
        super().__init__(parent, style="Card.TFrame")
        self.text = tk.Text(self, wrap="word", font=T.MONO, bg=T.OUT_BG, fg=T.TEXT,
                            relief="flat", padx=14, pady=10, highlightthickness=1,
                            highlightbackground=T.BORDER, highlightcolor=T.BORDER,
                            spacing1=1, spacing3=1, cursor="arrow")
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        self.text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        t = self.text
        t.tag_configure("h", font=T.FONT_H, foreground=T.ACCENT, spacing1=8, spacing3=4)
        t.tag_configure("label", foreground=T.MUTED)
        t.tag_configure("value", foreground=T.TEXT)
        t.tag_configure("strong", font=T.MONO_BOLD)
        t.tag_configure("dim", foreground=T.MUTED)
        t.tag_configure("ok", foreground=T.OK, background=T.OK_BG, font=T.MONO_BOLD)
        t.tag_configure("bad", foreground=T.BAD, background=T.BAD_BG, font=T.MONO_BOLD)
        t.tag_configure("note", foreground="#92400E", font=T.MONO)
        t.configure(state="disabled")

    # -- writing helpers -------------------------------------------------
    def _insert(self, text, *tags):
        self.text.configure(state="normal")
        self.text.insert("end", text, tags)
        self.text.configure(state="disabled")
        self.text.see("end")

    def clear(self):
        self.text.configure(state="normal")
        self.text.delete("1.0", "end")
        self.text.configure(state="disabled")

    def h(self, title):
        if self.text.index("end-1c") != "1.0":
            self._insert("\n")
        self._insert(title + "\n", "h")

    def kv(self, label, value, strong=False):
        self._insert(f"{label:<{self.LABEL_WIDTH}}", "label")
        self._insert(f"{value}\n", "strong" if strong else "value")

    def line(self, text="", tag="value"):
        self._insert(text + "\n", tag)

    def block(self, text, tag="value", indent=2):
        pad = " " * indent
        for ln in str(text).splitlines():
            self._insert(pad + ln + "\n", tag)

    def ok(self, text):
        self._insert(f" PASS  {text} \n", "ok")

    def bad(self, text):
        self._insert(f" FAIL  {text} \n", "bad")

    def check(self, condition, text):
        (self.ok if condition else self.bad)(text)

    def note(self, text):
        self._insert(f"Note: {text}\n", "note")


def fill_theory(widget: tk.Text, body: str) -> None:
    """Render theory text: '## ' lines become headings."""
    widget.configure(state="normal")
    widget.delete("1.0", "end")
    for line in body.splitlines():
        if line.startswith("## "):
            widget.insert("end", line[3:] + "\n", "h")
        else:
            widget.insert("end", line + "\n", "body")
    widget.configure(state="disabled")


def make_theory_text(parent) -> tk.Text:
    frame = ttk.Frame(parent, style="Card.TFrame")
    frame.pack(fill="both", expand=True)
    text = tk.Text(frame, wrap="word", bg=T.CARD, fg=T.TEXT, relief="flat",
                   padx=18, pady=12, highlightthickness=0, cursor="arrow")
    scroll = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
    text.configure(yscrollcommand=scroll.set)
    text.pack(side="left", fill="both", expand=True)
    scroll.pack(side="right", fill="y")
    text.tag_configure("h", font=("Segoe UI Semibold", 12), foreground=T.ACCENT, spacing1=12, spacing3=4)
    text.tag_configure("body", font=T.MONO, spacing1=1, spacing3=1)
    return text


class Page(ttk.Frame):
    KEY = ""
    TITLE = ""
    SUBTITLE = ""
    THEORY_KEY: str | None = None
    OUTPUT_HEIGHT = 14

    def __init__(self, parent, app):
        super().__init__(parent, style="TFrame", padding=(26, 18, 26, 18))
        self.app = app
        self._row = 0
        self._button_lines: list[ttk.Frame] = []

        ttk.Label(self, text=self.TITLE, style="Title.TLabel").pack(anchor="w")
        if self.SUBTITLE:
            ttk.Label(self, text=self.SUBTITLE, style="Sub.TLabel").pack(anchor="w", pady=(2, 10))

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True)

        demo = ttk.Frame(self.notebook, style="Card.TFrame", padding=(18, 14, 18, 14))
        self.notebook.add(demo, text="Demo")
        self.demo = demo

        self.form = ttk.Frame(demo, style="Card.TFrame")
        self.form.pack(fill="x")
        self.form.columnconfigure(1, weight=1)

        self.buttons = ttk.Frame(demo, style="Card.TFrame")
        self.buttons.pack(fill="x", pady=(10, 10))

        self.out = OutputPanel(demo)
        self.out.pack(fill="both", expand=True)
        self.out.text.configure(height=self.OUTPUT_HEIGHT)

        if self.THEORY_KEY:
            tab = ttk.Frame(self.notebook, style="Card.TFrame")
            self.notebook.add(tab, text="Theory & weaknesses")
            fill_theory(make_theory_text(tab), content.THEORY[self.THEORY_KEY])

        self.build()

    # -- to be implemented by each page --------------------------------------
    def build(self):
        raise NotImplementedError

    def on_show(self):
        """Called every time the page becomes visible."""

    # -- form helpers ------------------------------------------------------------
    def _label(self, text, hint=None):
        lbl = ttk.Frame(self.form, style="Card.TFrame")
        lbl.grid(row=self._row, column=0, sticky="nw", padx=(0, 14), pady=5)
        ttk.Label(lbl, text=text, style="Field.TLabel").pack(anchor="w")
        if hint:
            ttk.Label(lbl, text=hint, style="Hint.TLabel").pack(anchor="w")

    def add_entry(self, label, default="", hint=None, width=None, extra=None):
        """Single-line input. extra = [(button text, callback)] shown to the right."""
        self._label(label, hint)
        var = tk.StringVar(value=default)
        cell = ttk.Frame(self.form, style="Card.TFrame")
        cell.grid(row=self._row, column=1, sticky="ew", pady=5)
        entry = ttk.Entry(cell, textvariable=var, font=T.MONO, width=width or 20)
        entry.pack(side="left", fill="x" if width is None else None, expand=width is None)
        for text, cb in extra or []:
            ttk.Button(cell, text=text, style="Small.TButton",
                       command=self._safe(cb)).pack(side="left", padx=(8, 0))
        self._row += 1
        return var

    def add_text(self, label, default="", hint=None, height=3):
        """Multi-line input for messages."""
        self._label(label, hint)
        txt = tk.Text(self.form, height=height, wrap="word", font=T.MONO, relief="flat",
                      highlightthickness=1, highlightbackground=T.BORDER,
                      highlightcolor=T.ACCENT, padx=8, pady=6, undo=True)
        txt.insert("1.0", default)
        txt.grid(row=self._row, column=1, sticky="ew", pady=5)
        self._row += 1
        return txt

    def add_combo(self, label, values, default, hint=None, on_change=None):
        self._label(label, hint)
        var = tk.StringVar(value=default)
        box = ttk.Combobox(self.form, textvariable=var, values=values, state="readonly", width=18)
        box.grid(row=self._row, column=1, sticky="w", pady=5)
        if on_change:
            box.bind("<<ComboboxSelected>>", lambda _e: self._safe(on_change)())
        self._row += 1
        return var

    def add_section(self, text):
        ttk.Label(self.form, text=text, style="Section.TLabel").grid(
            row=self._row, column=0, columnspan=2, sticky="w", pady=(10, 2))
        self._row += 1

    def add_button(self, text, command, kind="primary", line=0):
        while len(self._button_lines) <= line:
            f = ttk.Frame(self.buttons, style="Card.TFrame")
            f.pack(fill="x", pady=(0, 6))
            self._button_lines.append(f)
        style = {"primary": "Primary.TButton", "secondary": "Secondary.TButton",
                 "danger": "Danger.TButton"}[kind]
        btn = ttk.Button(self._button_lines[line], text=text, style=style, command=self._safe(command))
        btn.pack(side="left", padx=(0, 8))
        return btn

    @staticmethod
    def get_text(widget: tk.Text) -> str:
        return widget.get("1.0", "end-1c")

    @staticmethod
    def set_text(widget: tk.Text, value: str) -> None:
        widget.delete("1.0", "end")
        widget.insert("1.0", value)

    @staticmethod
    def require(value: str, name: str) -> str:
        if not value.strip():
            raise ValueError(f"{name} is empty. Please type something first.")
        return value

    # -- error handling ----------------------------------------------------------
    def _safe(self, fn):
        """Wrap a callback: show any exception as a red FAIL line, never crash."""
        def run(*args):
            self.winfo_toplevel().configure(cursor="watch")
            self.update_idletasks()
            try:
                return fn(*args)
            except Exception as exc:  # noqa: BLE001 - every error must be shown, not raised
                self.out.h("Error")
                self.out.bad(str(exc) or exc.__class__.__name__)
            finally:
                self.winfo_toplevel().configure(cursor="")
        return run
