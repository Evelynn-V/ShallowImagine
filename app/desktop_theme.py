"""Visual styles for the native Windows desktop interface."""

from __future__ import annotations

import ctypes
import sys
import tkinter as tk
from tkinter import ttk


BACKGROUND = "#13141A"
SURFACE = "#1D1F29"
LINE = "#4D5063"
TEXT = "#F2F1F8"
MUTED = "#B9B9CC"
ACCENT = "#BAACFF"
ACCENT_TEXT = "#171323"
TRACE = "#29253C"
FONT = "Microsoft YaHei UI"


def apply_theme(root: tk.Tk) -> None:
    root.configure(background=BACKGROUND)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", font=(FONT, 10), foreground=TEXT, background=BACKGROUND)
    for variant, border in (
        ("Panel", LINE),
        ("Editor", "#76798E"),
        ("FocusedEditor", ACCENT),
    ):
        style.configure(
            variant + ".TFrame", background=SURFACE, borderwidth=1,
            bordercolor=border, lightcolor=border, darkcolor=border, relief="solid",
        )

    style.configure("Surface.TFrame", background=SURFACE)
    style.configure("Title.TLabel", font=(FONT, 33, "bold"))
    style.configure("Wordmark.TLabel", font=("Segoe UI", 13), foreground=MUTED)
    style.configure("Domain.TLabel", font=(FONT, 17, "bold"), background=SURFACE)
    style.configure("Section.TLabel", font=(FONT, 19, "bold"))
    style.configure("Muted.TLabel", foreground=MUTED)
    style.configure("Field.TLabel", font=(FONT, 11, "bold"), background=SURFACE, foreground=MUTED)
    style.configure("Panel.TSeparator", background=LINE)

    for variant, foreground, normal, active, pressed, padding, font in (
        ("Primary", ACCENT_TEXT, ACCENT, "#CDC3FF", "#A99DF2", (21, 9), (FONT, 12, "bold")),
        ("Quiet", MUTED, SURFACE, "#282B38", "#34364A", (7, 5), (FONT, 10)),
    ):
        name = variant + ".TButton"
        style.configure(
            name, foreground=foreground, padding=padding, font=font, background=normal,
            borderwidth=1, bordercolor=normal, darkcolor=normal, lightcolor=normal,
            focuscolor=foreground, focusthickness=1, relief="flat",
        )
        states = [("pressed", pressed), ("active", active)]
        style.map(
            name, background=states, lightcolor=states, darkcolor=states,
            bordercolor=[("focus", foreground), *states],
            foreground=[("active", TEXT if variant == "Quiet" else ACCENT_TEXT)],
        )

    style.configure(
        "Options.TCombobox", padding=(7, 5), foreground=TEXT, fieldbackground=SURFACE,
        background=SURFACE, bordercolor=LINE, lightcolor=SURFACE, darkcolor=SURFACE,
        arrowcolor=MUTED, selectbackground=TRACE, selectforeground=TEXT,
    )
    style.map(
        "Options.TCombobox", fieldbackground=[("readonly", SURFACE)],
        foreground=[("readonly", TEXT)], bordercolor=[("focus", ACCENT)],
    )
    style.configure(
        "Panel.Vertical.TScrollbar", width=9, arrowsize=9, background="#66697F",
        troughcolor=SURFACE, bordercolor=SURFACE, lightcolor=SURFACE, darkcolor=SURFACE,
        arrowcolor=TEXT,
    )
    root.option_add("*TCombobox*Listbox.background", SURFACE)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", TRACE)
    root.option_add("*TCombobox*Listbox.selectForeground", TEXT)
    root.option_add("*TCombobox*Listbox.font", (FONT, 10))


def apply_window_caption(root: tk.Tk) -> None:
    if sys.platform != "win32":
        return
    try:
        parent = ctypes.windll.user32.GetParent
        parent.argtypes = [ctypes.c_void_p]
        parent.restype = ctypes.c_void_p
        hwnd = parent(root.winfo_id())
        set_attribute = ctypes.windll.dwmapi.DwmSetWindowAttribute
        for attribute, value in ((20, 1), (35, 0x14110F), (36, 0xF8F1F2)):
            data = ctypes.c_uint(value)
            set_attribute(ctypes.c_void_p(hwnd), attribute, ctypes.byref(data), ctypes.sizeof(data))
    except (AttributeError, OSError):
        pass
