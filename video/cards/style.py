import os
from manim import *
import numpy as np

BG = "#F0F0F0"
INK = "#111111"
QUIET = "#6B6B6B"
PURPLE = "#7C3AED"
BLUE = "#2F80FF"
GOOD = "#16A34A"
BAD = "#DC2626"
FONT = "Inter"

config.background_color = BG
config.frame_rate = 30


def T(text, size=36, weight=BOLD, color=INK):
    return Text(text, font=FONT, weight=weight, color=color).scale(size / 48)


# ---------- background pattern: faint generic racing icons ----------
def wheel_icon():
    c = Circle(radius=0.22, stroke_width=3)
    hub = Dot(radius=0.04)
    spokes = VGroup(*[Line(ORIGIN, 0.22 * np.array([np.cos(a), np.sin(a), 0]), stroke_width=3)
                      for a in (PI / 2, PI / 2 + 2 * PI / 3, PI / 2 + 4 * PI / 3)])
    return VGroup(c, hub, spokes)


def flag_icon():
    pole = Line(DOWN * 0.25, UP * 0.25, stroke_width=3).shift(LEFT * 0.15)
    sq = VGroup()
    for i in range(3):
        for j in range(2):
            s = Square(0.1, stroke_width=0, fill_opacity=1 if (i + j) % 2 == 0 else 0.25)
            s.move_to(LEFT * 0.1 + RIGHT * (i * 0.1) + UP * (0.2 - j * 0.1))
            sq.add(s)
    return VGroup(pole, sq)


def trophy_icon():
    cup = Polygon([-0.17, 0.2, 0], [0.17, 0.2, 0], [0.1, -0.05, 0], [-0.1, -0.05, 0], stroke_width=3)
    stem = Line([0, -0.05, 0], [0, -0.17, 0], stroke_width=3)
    base = Line([-0.12, -0.2, 0], [0.12, -0.2, 0], stroke_width=3)
    return VGroup(cup, stem, base)


def pad_icon():
    body = RoundedRectangle(width=0.5, height=0.28, corner_radius=0.12, stroke_width=3)
    dpad = VGroup(Line(LEFT * 0.06, RIGHT * 0.06, stroke_width=3), Line(DOWN * 0.06, UP * 0.06, stroke_width=3))
    dpad.shift(LEFT * 0.12)
    btns = VGroup(Dot(radius=0.03).shift(RIGHT * 0.1 + UP * 0.03), Dot(radius=0.03).shift(RIGHT * 0.15 + DOWN * 0.03))
    return VGroup(body, dpad, btns)


def pattern():
    makers = [wheel_icon, flag_icon, trophy_icon, pad_icon]
    g = VGroup()
    k = 0
    for row, y in enumerate(np.arange(-4.2, 4.6, 1.15)):
        offset = 0.65 if row % 2 else 0
        for x in np.arange(-7.8 + offset, 8.2, 1.3):
            icon = makers[k % 4]()
            icon.move_to([x, y, 0])
            g.add(icon)
            k += 1
    g.set_color(INK)
    g.set_stroke(opacity=0.05)
    g.set_fill(opacity=0.05)
    for icon in g:
        for sub in icon.family_members_with_points():
            if isinstance(sub, (Dot, Square)):
                sub.set_fill(INK, opacity=0.06)
    return g


def chip(text, color=PURPLE, size=24):
    t = T(text, size=size, weight=SEMIBOLD, color=WHITE)
    bg = RoundedRectangle(width=t.width + 0.5, height=t.height + 0.32, corner_radius=0.18,
                          fill_color=color, fill_opacity=1, stroke_width=0)
    return VGroup(bg, t.move_to(bg))


SFX_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sfx") + os.sep
SPEED = 0.72  # < 1 = faster


class FastScene(Scene):
    def play(self, *args, **kwargs):
        if "run_time" in kwargs:
            kwargs["run_time"] *= SPEED
        super().play(*args, **kwargs)

    def wait(self, duration=1.0, **kwargs):
        super().wait(duration * SPEED, **kwargs)

    def sfx(self, name, gain=0, offset=0):
        print(f"CUE {self.time:6.2f}s  {name}", flush=True)
        self.add_sound(SFX_DIR + name + ".wav", time_offset=offset, gain=gain)


