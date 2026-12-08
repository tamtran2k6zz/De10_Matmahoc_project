"""Bảng màu và kiểu điều khiển dùng chung cho các màn hình Tkinter."""

import tkinter as tk
from tkinter import ttk


NAV = "#0E182A"
BASE = "#152137"
CARD = "#1C2B42"
INSET = "#132035"
LINE = "#3F536C"
TEXT = "#F3F7FA"
MUTED = "#B6C5D5"
MINT = "#78E2BC"
INK = "#092C24"
ERROR = "#FFB5AA"
FONT = "Segoe UI"


def configure(root):
    s = ttk.Style(root)
    s.theme_use("clam")
    root.configure(background=BASE)
    s.configure(".", background=CARD, foreground=TEXT, font=(FONT, 10))
    s.configure("TFrame", background=CARD)
    s.configure("Base.TFrame", background=BASE)
    s.configure("TLabel", background=CARD, foreground=TEXT)
    s.configure("Title.TLabel", background=BASE, font=(FONT, 24, "bold"))
    s.configure("Sub.TLabel", background=BASE, foreground=MUTED)
    s.configure("PanelTitle.TLabel", font=(FONT, 13, "bold"))
    s.configure("Hint.TLabel", foreground=MUTED)
    s.configure("Info.TLabel", background=BASE, foreground=MINT)
    s.configure("Error.TLabel", background=BASE, foreground=ERROR)
    s.configure("TEntry", fieldbackground=INSET, foreground=TEXT, insertcolor=TEXT,
                bordercolor=LINE, lightcolor=LINE, darkcolor=LINE, padding=(9, 6))
    s.configure("TSpinbox", fieldbackground=INSET, foreground=TEXT, insertcolor=TEXT,
                background=CARD, arrowcolor=TEXT, bordercolor=LINE, padding=(4, 5))
    for name in ("TEntry", "TSpinbox"):
        for option in ("bordercolor", "lightcolor", "darkcolor"):
            s.map(name, **{option: [("focus", MINT)]})
    for name, normal, hover, fg in (
        ("TButton", "#2D415A", "#3A526D", TEXT),
        ("Primary.TButton", MINT, "#A0EFD3", INK),
        ("Danger.TButton", "#432F3D", "#603C48", ERROR),
        ("Nav.TButton", NAV, "#233751", MUTED),
        ("Current.Nav.TButton", "#223D48", "#294C56", MINT),
    ):
        s.configure(name, background=normal, foreground=fg, borderwidth=0,
                    focuscolor=fg, focusthickness=1, anchor="center", padding=(12, 8))
        s.map(name, background=[("disabled", "#29384A"), ("pressed", hover), ("active", hover)],
              foreground=[("disabled", "#99A9B9")])
    for name in ("Nav.TButton", "Current.Nav.TButton"):
        s.configure(name, anchor="w", padding=(12, 9))
    s.configure("TCheckbutton", background=CARD, foreground=TEXT, focuscolor=MINT,
                indicatorbackground=INSET, indicatorforeground=INK)
    s.map("TCheckbutton", background=[("active", CARD)], indicatorbackground=[("selected", MINT)])
    s.configure("Treeview", background=CARD, fieldbackground=CARD, foreground=TEXT,
                borderwidth=0, rowheight=38, font=(FONT, 11))
    s.map("Treeview", background=[("selected", "#255452")], foreground=[("selected", TEXT)])
    s.configure("Treeview.Heading", background="#263950", foreground=MUTED, relief="flat",
                font=(FONT, 10, "bold"), padding=(6, 7))
    s.map("Treeview.Heading", background=[("active", "#2C425B")])
    s.configure("Vertical.TScrollbar", background="#435973", troughcolor=CARD, borderwidth=0,
                arrowcolor=MUTED)


def lock_mark(parent):
    mark = tk.Canvas(parent, width=42, height=42, bg=NAV, highlightthickness=0, takefocus=False)
    mark.create_oval(1, 1, 41, 41, fill="#1D3C43", outline="")
    mark.create_arc(14, 9, 28, 26, start=0, extent=180, style="arc", outline=MINT, width=2)
    mark.create_rectangle(11, 18, 31, 32, outline=MINT, width=2)
    mark.create_line(21, 22, 21, 27, fill=MINT, width=2)
    return mark
