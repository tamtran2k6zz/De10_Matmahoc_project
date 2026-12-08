"""Bảng màu và kiểu điều khiển hiện đại cho các màn hình Tkinter."""

import tkinter as tk
from tkinter import ttk


# Bảng màu Slate Dark + Emerald Accent
NAV = "#090D16"
BASE = "#0F172A"
CARD = "#162033"
CARD_ALT = "#1B2840"
INSET = "#0B1120"
LINE = "#25344D"
LINE_SOFT = "#1E2B40"

TEXT = "#F8FAFC"
MUTED = "#94A3B8"
SUBTLE = "#64748B"

MINT = "#10B981"
MINT_HOVER = "#34D399"
MINT_SOFT = "#11332E"
INK = "#042219"

WARN = "#F59E0B"
INFO_BG = "#0F2928"
ERROR = "#F87171"
ERROR_BG = "#2D161E"
ERROR_HOVER = "#451F2B"

FONT = "Segoe UI"


def configure(root):
    s = ttk.Style(root)
    s.theme_use("clam")
    root.configure(background=BASE)

    s.configure(".", background=CARD, foreground=TEXT, font=(FONT, 10))
    s.configure("TFrame", background=CARD)
    s.configure("Base.TFrame", background=BASE)
    s.configure("Inset.TFrame", background=INSET)
    s.configure("Nav.TFrame", background=NAV)

    # Nhãn văn bản
    s.configure("TLabel", background=CARD, foreground=TEXT, font=(FONT, 10))
    s.configure("Field.TLabel", background=CARD, foreground=MUTED, font=(FONT, 9, "bold"))
    s.configure("Title.TLabel", background=BASE, foreground=TEXT, font=(FONT, 22, "bold"))
    s.configure("Sub.TLabel", background=BASE, foreground=MUTED, font=(FONT, 10))
    s.configure("PanelTitle.TLabel", background=CARD, foreground=TEXT, font=(FONT, 12, "bold"))
    s.configure("InsetTitle.TLabel", background=INSET, foreground=TEXT, font=(FONT, 10, "bold"))
    s.configure("Inset.TLabel", background=INSET, foreground=MUTED, font=(FONT, 9))
    s.configure("Hint.TLabel", background=CARD, foreground=MUTED, font=(FONT, 9))
    s.configure("Badge.TLabel", background=INSET, foreground=MINT_HOVER, font=(FONT, 9, "bold"), padding=(10, 4))

    # Thanh thông báo (Banner)
    s.configure("Info.TLabel", background=INFO_BG, foreground=MINT_HOVER, font=(FONT, 9), padding=(12, 8))
    s.configure("Error.TLabel", background=ERROR_BG, foreground=ERROR, font=(FONT, 9), padding=(12, 8))

    # Ô nhập liệu & Spinbox
    s.configure(
        "TEntry",
        fieldbackground=INSET,
        foreground=TEXT,
        insertcolor=MINT_HOVER,
        bordercolor=LINE,
        lightcolor=INSET,
        darkcolor=INSET,
        borderwidth=1,
        relief="flat",
        padding=(12, 9),
        font=(FONT, 10),
    )
    s.configure(
        "TSpinbox",
        fieldbackground=CARD,
        foreground=TEXT,
        insertcolor=MINT_HOVER,
        background=CARD_ALT,
        arrowcolor=MUTED,
        bordercolor=LINE,
        lightcolor=CARD,
        darkcolor=CARD,
        borderwidth=1,
        padding=(8, 6),
        font=(FONT, 10),
    )
    for name in ("TEntry", "TSpinbox"):
        s.map(
            name,
            bordercolor=[("focus", MINT), ("active", "#364B6D")],
            lightcolor=[("focus", MINT)],
            darkcolor=[("focus", MINT)],
        )

    # Các kiểu nút bấm
    button_specs = (
        ("TButton", "#1E293B", "#2B3B55", TEXT),
        ("Ghost.TButton", CARD, "#22314A", MUTED),
        ("Primary.TButton", MINT, MINT_HOVER, INK),
        ("Danger.TButton", ERROR_BG, ERROR_HOVER, ERROR),
        ("Nav.TButton", NAV, "#141D2E", MUTED),
        ("Current.Nav.TButton", "#13292D", "#173439", MINT_HOVER),
    )
    for name, normal, hover, fg in button_specs:
        s.configure(
            name,
            background=normal,
            foreground=fg,
            borderwidth=0,
            focuscolor=fg, focusthickness=1,
            anchor="center",
            padding=(15, 9),
            font=(FONT, 10, "bold" if name in ("Primary.TButton", "Current.Nav.TButton") else "normal"),
        )
        s.map(
            name,
            background=[("disabled", "#172133"), ("pressed", hover), ("active", hover)],
            foreground=[("disabled", "#475569"), ("active", TEXT if name == "Ghost.TButton" else fg)],
        )

    for name in ("Nav.TButton", "Current.Nav.TButton"):
        s.configure(name, anchor="w", padding=(14, 10))

    # Checkbutton (trên nền Card và nền Inset)
    for style_name, bg in (("TCheckbutton", CARD), ("Inset.TCheckbutton", INSET)):
        s.configure(
            style_name,
            background=bg,
            foreground=TEXT,
            focuscolor=MINT_HOVER,
            indicatorbackground=CARD_ALT if bg == INSET else INSET,
            indicatorforeground=INK,
            indicatormargin=(0, 2, 6, 2),
            font=(FONT, 9),
        )
        s.map(
            style_name,
            background=[("active", bg)],
            foreground=[("active", TEXT)],
            indicatorbackground=[("selected", MINT), ("active", "#2B3D5B")],
        )

    # Bảng danh sách tài khoản (loại bỏ viền thô của clam)
    s.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    s.configure(
        "Treeview",
        background=CARD,
        fieldbackground=CARD,
        foreground=TEXT,
        borderwidth=0,
        rowheight=44,
        font=(FONT, 10),
    )
    s.map(
        "Treeview",
        background=[("selected", MINT_SOFT)],
        foreground=[("selected", "#E6FFF6")],
    )
    s.configure(
        "Treeview.Heading",
        background=INSET,
        foreground=MUTED,
        relief="flat",
        borderwidth=0,
        font=(FONT, 9, "bold"),
        padding=(12, 10),
    )
    s.map("Treeview.Heading", background=[("active", "#131D33")], foreground=[("active", TEXT)])

    # Thanh cuộn mảnh
    s.configure(
        "Vertical.TScrollbar",
        background="#2A3B57",
        troughcolor=CARD,
        bordercolor=CARD,
        arrowcolor=MUTED,
        borderwidth=0,
        width=10,
    )
    s.map("Vertical.TScrollbar", background=[("active", "#3D547A")])

    # Đường phân cách
    s.configure("TSeparator", background=LINE)


def lock_mark(parent, size=40, bg=NAV):
    """Biểu tượng ổ khóa vector gọn gàng."""
    mark = tk.Canvas(parent, width=size, height=size, bg=bg, highlightthickness=0, takefocus=False)
    pad = 2
    mark.create_oval(pad, pad, size - pad, size - pad, fill=MINT_SOFT, outline="#1C4D45", width=1.5)
    cx = size / 2
    # Quai khóa
    mark.create_arc(
        cx - 6.5, size * 0.24, cx + 6.5, size * 0.56,
        start=0, extent=180, style="arc", outline=MINT_HOVER, width=2.2
    )
    # Thân khóa
    mark.create_rectangle(
        cx - 9, size * 0.43, cx + 9, size * 0.74,
        fill=MINT_SOFT, outline=MINT_HOVER, width=2
    )
    # Lỗ khóa
    mark.create_oval(cx - 2, size * 0.53, cx + 2, size * 0.53 + 4, fill=MINT_HOVER, outline="")
    mark.create_line(cx, size * 0.57, cx, size * 0.66, fill=MINT_HOVER, width=2)
    return mark


def status_dot(parent, active, bg=NAV):
    """Chấm trạng thái kho mở/khóa."""
    dot = tk.Canvas(parent, width=10, height=10, bg=bg, highlightthickness=0, takefocus=False)
    color = MINT_HOVER if active else SUBTLE
    dot.create_oval(1, 1, 9, 9, fill=color, outline="")
    return dot