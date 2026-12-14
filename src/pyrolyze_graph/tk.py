"""Tk adapter using a native Canvas."""

import tkinter as tk

from .scene import Scene


class Canvas(tk.Canvas):
    def __init__(self, parent, scene):
        super().__init__(
            parent, highlightthickness=0, takefocus=True, width=1, height=1
        )
        self.scene = scene
        self.pending = None
        scene.invalidate = self.refresh
        self.bind("<Configure>", lambda e: scene.resize(e.width, e.height))
        self.bind("<Map>", lambda e: self.refresh())
        self.bind("<Unmap>", lambda e: self.stop())
        self.bind("<Destroy>", lambda e: self.stop())
        self.bind("<ButtonPress-1>", self.down)
        self.bind("<Motion>", self.move)
        self.bind(
            "<Leave>", lambda e: scene.move(-1e6, -1e6) if not scene.press else None
        )
        self.bind("<ButtonRelease-1>", lambda e: scene.up(e.x, e.y))
        self.bind("<MouseWheel>", lambda e: scene.wheel(e.x, e.y, e.delta))
        if self.tk.call("tk", "windowingsystem") == "x11":
            self.bind("<Button-4>", lambda e: scene.wheel(e.x, e.y, 1))
            self.bind("<Button-5>", lambda e: scene.wheel(e.x, e.y, -1))
        self.bind("<Key>", lambda e: "break" if scene.key(e.keysym) else None)

    def down(self, e):
        self.focus_set()
        self.scene.down(e.x, e.y)

    def move(self, e):
        self.scene.move(e.x, e.y)
        self.configure(cursor="hand2" if self.scene.hit(e.x, e.y) else "")

    def stop(self):
        if self.pending is not None:
            self.after_cancel(self.pending)
            self.pending = None

    def refresh(self):
        if self.pending is None and self.winfo_ismapped():
            self.pending = self.after_idle(self.draw)

    def draw(self):
        self.pending = None
        self.scene.step()
        self.delete("all")
        self.configure(background=self.scene.graph.palette.background)
        self.scene.paint(self)
        if self.scene.remaining:
            self.pending = self.after(16, self.draw)

    def line(self, points, color, width):
        self.create_line(*points, fill=color, width=width)

    def card(self, center, w, h, fill, stroke, weight):
        x, y = center
        a, b, c, d = x - w / 2, y - h / 2, x + w / 2, y + h / 2
        r = h * 0.3
        self.create_polygon(
            a + r,
            b,
            c - r,
            b,
            c,
            b,
            c,
            b + r,
            c,
            d - r,
            c,
            d,
            c - r,
            d,
            a + r,
            d,
            a,
            d,
            a,
            d - r,
            a,
            b + r,
            a,
            b,
            smooth=True,
            fill=fill,
            outline=stroke,
            width=weight,
        )

    def text(self, center, label, color, size):
        self.create_text(
            *center,
            text=label,
            fill=color,
            font=("Helvetica", -max(1, round(size)), "bold"),
        )


def attach(parent, scene: Scene):
    canvas = Canvas(parent, scene)
    canvas.pack(fill="both", expand=True)
    return canvas.stop
