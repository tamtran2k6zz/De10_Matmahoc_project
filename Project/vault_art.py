"""Paint the local Three.js scene into a native, non-focusable Tk canvas."""

import json
import tkinter as tk
from functools import lru_cache
from pathlib import Path

import appearance as ui


@lru_cache(maxsize=1)
def _renderer():
    import quickjs

    context = quickjs.Context()
    bundle = Path(__file__).with_name("art") / "vault.bundle.js"
    context.eval(bundle.read_text(encoding="utf-8"))
    return context.get("drawVault")


@lru_cache(maxsize=50)
def projected_faces(opened, step):
    import quickjs

    try:
        return json.loads(_renderer()(opened, step / 12))
    except quickjs.JSException as exc:
        raise ValueError("Không thể dựng mô hình két sắt.") from exc


class VaultArt(tk.Canvas):
    def __init__(self, parent, opened):
        super().__init__(parent, bg=ui.NAV, width=160, height=160,
                         highlightthickness=0, takefocus=False)
        self.opened = opened
        self.step = 0
        self.pending = None
        self.bind("<Map>", self.schedule)
        self.bind("<Configure>", self.schedule)
        self.bind("<B1-Motion>", self.rotate)
        self.bind("<Destroy>", self.cancel)

    def rotate(self, event):
        step = round(24 * event.x / max(1, self.winfo_width()) - 12)
        step = max(-12, min(12, step))
        if step != self.step:
            self.step = step
            self.schedule()

    def schedule(self, _event=None):
        if self.pending is None:
            self.pending = self.after_idle(self.paint)

    def cancel(self, _event):
        if self.pending is not None:
            self.after_cancel(self.pending)
            self.pending = None

    def paint(self):
        self.pending = None
        if not self.winfo_ismapped():
            return
        width, height = self.winfo_width(), self.winfo_height()
        size = min(width - 12, height - 6, 248)
        if size < 12:
            return
        cx, cy = width / 2, height / 2
        self.delete("all")
        # A quiet drafting grid behind the model keeps its silhouette legible.
        for x in range(-4, 5):
            for y in range(-3, 4):
                px, py = cx + x * size / 9, cy + y * size / 9
                self.create_rectangle(px, py, px + 1, py + 1, fill="#29403F", outline="")
        try:
            faces = projected_faces(self.opened, self.step)
        except (ImportError, OSError, RuntimeError, ValueError):
            # The textual state and all vault controls still work without the artwork.
            self.create_oval(cx-14, cy-16, cx+14, cy+13, outline=ui.MINT_HOVER, width=3)
            self.create_rectangle(cx-20, cy-2, cx+20, cy+21, fill=ui.MINT_SOFT, outline=ui.MINT_HOVER)
            return
        scale = size / 2000
        for color, points in faces:
            coords = []
            for x, y in zip(points[::2], points[1::2]):
                coords.extend((cx + x * scale, cy + y * scale))
            self.create_polygon(coords, fill=color, outline=color, width=1, tags="model")
