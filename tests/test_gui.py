"""GUI integration test: open every page, press every button, feed invalid input.

The app must never raise: errors have to appear as FAIL lines in the output panel.
"""

import tkinter as tk
from tkinter import ttk

import pytest

from cryptolab.gui.app import NAVIGATION, CryptoLabApp
from cryptolab.gui.base import Page


ESCAPED = []   # exceptions that got past Page._safe (must stay empty)


@pytest.fixture(scope="module")
def app():
    try:
        a = CryptoLabApp()
    except tk.TclError as exc:          # no display available (e.g. CI server)
        pytest.skip(f"Tk not available: {exc}")
    a.withdraw()
    a.report_callback_exception = lambda *exc: ESCAPED.append(exc)
    yield a
    a.destroy()
    assert not ESCAPED, ESCAPED


def _buttons(widget):
    for child in widget.winfo_children():
        if isinstance(child, ttk.Button):
            yield child
        yield from _buttons(child)


def _output(page):
    return page.out.text.get("1.0", "end")


ALL_KEYS = [key for _, items in NAVIGATION for key, _, _ in items]


# Buttons that are EXPECTED to report an input error with the default inputs,
# because the default message is plaintext, not valid ciphertext:
#   transposition: 25 letters is not a multiple of the key length 6
#   playfair:      25 letters is odd, Playfair ciphertext is always even
EXPECTED_ERRORS = {("transposition", "Decrypt message"), ("playfair", "Decrypt message")}


@pytest.mark.parametrize("key", ALL_KEYS)
def test_every_button_runs_without_crashing(app, key):
    page = app.show(key)
    if not isinstance(page, Page):
        return  # text-only page
    errors = set()
    for btn in list(_buttons(page.demo)):
        if key == "home" and not btn.cget("text").startswith("Run self-test"):
            continue  # navigation shortcuts
        btn.invoke()            # exceptions inside are caught and shown by Page._safe
        app.update()
        if "\nError\n" in "\n" + _output(page):
            errors.add((key, btn.cget("text")))
    assert errors <= EXPECTED_ERRORS, errors
    assert not ESCAPED, ESCAPED


INVALID = {
    "caesar": [("key", "abc")],
    "mono": [("key", "ABC")],
    "transposition": [("key", "!")],
    "des": [("key", "XYZ")],
    "des_rounds": [("block", "123")],
    "aes": [("key", "00")],
    "rsa_toy": [("p", "60")],
    "otp": [("secret", "!!!")],
}


@pytest.mark.parametrize("key", list(INVALID))
def test_invalid_input_is_reported_not_raised(app, key):
    page = app.show(key)
    for attr, value in INVALID[key]:
        getattr(page, attr).set(value)
    first = next(iter(_buttons(page.buttons)))
    first.invoke()
    app.update()
    assert "FAIL" in _output(page)


def test_empty_message_is_reported(app):
    page = app.show("caesar")
    page.key.set("3")
    page.set_text(page.msg, "")
    next(iter(_buttons(page.buttons))).invoke()
    assert "empty" in _output(page)
