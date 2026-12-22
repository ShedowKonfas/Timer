"""Монохромные иконки: Tk Canvas для окна, Pillow для системного трея."""

import math
import sys
from pathlib import Path

FG = "#f2f2f2"


def icon_path():
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).parent))
    return base / "icon.ico"


def draw_icon(canvas, kind, size=24, color=FG):
    canvas.delete("all")
    cx = cy = size / 2

    if kind == "menu":
        inset = size * 0.28
        for offset in (-0.22, 0, 0.22):
            y = cy + size * offset
            canvas.create_line(inset, y, size - inset, y, fill=color, width=2)
    elif kind == "close":
        inset = size * 0.3
        canvas.create_line(inset, inset, size - inset, size - inset, fill=color, width=2)
        canvas.create_line(size - inset, inset, inset, size - inset, fill=color, width=2)
    elif kind == "pin":
        canvas.create_line(cx - size * 0.22, cy - size * 0.26,
                           cx + size * 0.22, cy - size * 0.26, fill=color, width=2)
        canvas.create_polygon(
            cx - size * 0.15, cy - size * 0.22,
            cx + size * 0.15, cy - size * 0.22,
            cx + size * 0.08, cy + size * 0.08,
            cx - size * 0.08, cy + size * 0.08,
            outline=color, fill="", width=2,
        )
        canvas.create_line(cx, cy + size * 0.08, cx, cy + size * 0.30,
                           fill=color, width=2)
    elif kind == "repeat":
        r = size * 0.26
        canvas.create_arc(cx - r, cy - r, cx + r, cy + r, start=40, extent=280,
                          style="arc", outline=color, width=2)
        angle = math.radians(320)
        ax, ay = cx + r * math.cos(angle), cy + r * math.sin(angle)
        canvas.create_line(ax, ay, ax - size * 0.10, ay - size * 0.01,
                           fill=color, width=2)
        canvas.create_line(ax, ay, ax + size * 0.02, ay - size * 0.10,
                           fill=color, width=2)
    elif kind == "stopwatch":
        r = size * 0.34
        canvas.create_oval(cx - r, cy - r + size * 0.04, cx + r, cy + r + size * 0.04,
                           outline=color, width=2)
        canvas.create_line(cx, cy + size * 0.04, cx + r * 0.6, cy - r * 0.35,
                           fill=color, width=2)
        canvas.create_line(cx, cy - r + size * 0.04, cx, cy - r - size * 0.06,
                           fill=color, width=2)
        canvas.create_line(cx - size * 0.09, cy - r - size * 0.06,
                           cx + size * 0.09, cy - r - size * 0.06, fill=color, width=2)
    elif kind == "timer":
        r = size * 0.31
        top = cy - r + size * 0.06
        canvas.create_oval(cx - r, top, cx + r, top + 2 * r, outline=color, width=2)
        canvas.create_line(cx, cy + size * 0.04, cx, top + r * 0.6, fill=color, width=2)
        canvas.create_line(cx, cy + size * 0.04, cx + r * 0.55,
                           cy + size * 0.12, fill=color, width=2)
        canvas.create_line(cx - r * 0.5, top + 2 * r, cx - r * 0.8,
                           top + 2 * r + size * 0.09, fill=color, width=2)
        canvas.create_line(cx + r * 0.5, top + 2 * r, cx + r * 0.8,
                           top + 2 * r + size * 0.09, fill=color, width=2)
        canvas.create_arc(cx - r * 1.35, top - size * 0.14, cx - r * 0.25,
                          top + size * 0.16, start=20, extent=160, style="arc",
                          outline=color, width=2)
        canvas.create_arc(cx + r * 0.25, top - size * 0.14, cx + r * 1.35,
                          top + size * 0.16, start=0, extent=160, style="arc",
                          outline=color, width=2)
    elif kind == "settings":
        points = []
        for i in range(16):
            angle = math.pi * i / 8
            radius = size * (0.36 if i % 2 == 0 else 0.27)
            points.extend((cx + radius * math.cos(angle),
                           cy + radius * math.sin(angle)))
        canvas.create_polygon(points, outline=color, fill="", width=2, smooth=False)
        r = size * 0.11
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r, outline=color, width=2)


def tray_image():
    """Иконка 64×64 для трея; нужна Pillow."""
    from PIL import Image, ImageDraw

    size = 64
    try:
        with Image.open(icon_path()) as icon:
            return icon.convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    except (OSError, ValueError):
        pass

    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((6, 10, 58, 62), fill=(14, 14, 17, 255),
                 outline=(245, 245, 245, 255), width=3)
    draw.line((32, 36, 46, 22), fill=(245, 245, 245, 255), width=5)
    draw.ellipse((27, 31, 37, 41), fill=(245, 245, 245, 255))
    draw.line((27, 9, 37, 9), fill=(245, 245, 245, 255), width=5)
    draw.line((32, 9, 32, 14), fill=(245, 245, 245, 255), width=3)
    draw.rounded_rectangle((47, 24, 55, 38), radius=3,
                           fill=(245, 245, 245, 255))
    return image
