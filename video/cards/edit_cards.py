"""
Edit templates: timestamp cards (real check-in numbers), a time-skip card, and the pause-menu gag.

Render examples:
  manim -qh --frame_rate 30 edit_cards.py Stamp1 Stamp2 Stamp3 DayLater PauseMenu
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style import *

HERE = os.path.dirname(os.path.abspath(__file__))
MONO = "DejaVu Sans Mono"
FRAME = os.path.join(HERE, "..", "sees", "raw.png")


def Mono(text, size=40, color=WHITE, weight=NORMAL):
    return Text(text, font=MONO, weight=weight, color=color).scale(size / 48)


class StampCard(FastScene):
    """Black screen, lines typed out like a log. Values come from real check-ins."""
    lines = ["DEC 8  ·  12:19 PM", "step 60,532", "random moves  97%"]

    def construct(self):
        self.camera.background_color = "#000000"
        rows = VGroup(*[Mono(t, 54 if i == 0 else 36, WHITE if i == 0 else "#B8BCC6", BOLD if i == 0 else NORMAL)
                        for i, t in enumerate(self.lines)]).arrange(DOWN, buff=0.35, aligned_edge=LEFT)
        rows.move_to(ORIGIN).to_edge(LEFT, buff=1.6)
        cursor = Rectangle(width=0.22, height=0.5, fill_color=WHITE, fill_opacity=1, stroke_width=0)
        self.wait(0.3)
        for row in rows:
            n = len(row)
            cursor.next_to(row[0], LEFT, buff=0).align_to(row, DOWN)
            self.add(cursor)
            for k in range(n):
                if k % 2 == 0:
                    self.sfx("tick", gain=-16)
                self.add(row[k])
                cursor.next_to(row[k], RIGHT, buff=0.04).align_to(row, DOWN).set_height(row.height * 1.05)
                self.wait(0.045)
            self.wait(0.25)
        for _ in range(3):
            self.remove(cursor); self.wait(0.35); self.add(cursor); self.wait(0.35)


class Stamp1(StampCard):
    lines = ["DEC 8  ·  12:19 PM", "step 60,532", "random moves  97%"]


class Stamp2(StampCard):
    lines = ["DEC 8  ·  7:55 PM", "step 1,255,236", "random moves  55%"]


class Stamp3(StampCard):
    lines = ["DEC 9  ·  9:03 AM", "step 2,740,800", "avg score 1.0 → 5.7"]


class DayLater(FastScene):
    text = "ONE DAY LATER"

    def construct(self):
        self.camera.background_color = "#000000"
        t = Text(self.text, font=FONT, weight=ULTRABOLD, color=WHITE).scale(1.6)
        bar = Rectangle(width=t.width, height=0.1, fill_color=BLUE, fill_opacity=1, stroke_width=0)
        bar.next_to(t, DOWN, buff=0.25)
        self.sfx("whoosh", gain=-6)
        self.play(FadeIn(t, scale=1.25), run_time=0.35)
        self.play(GrowFromCenter(bar), run_time=0.35)
        self.wait(1.4)
        self.play(FadeOut(VGroup(t, bar), scale=0.95), run_time=0.3)


class PauseMenu(FastScene):
    """Real frame from the run freezes, dims, and a pause menu picks 'Learn something'."""

    def construct(self):
        bg = ImageMobject(FRAME)
        bg.height = config.frame_height
        if bg.width < config.frame_width:
            bg.width = config.frame_width
        self.add(bg)
        self.wait(0.4)
        dim = Rectangle(width=16, height=9, fill_color=BLACK, fill_opacity=0, stroke_width=0)
        self.sfx("tick", gain=-4)
        self.play(dim.animate.set_fill(opacity=0.62), run_time=0.25)
        paused = Text("PAUSED", font=FONT, weight=ULTRABOLD, color=WHITE).scale(1.1).shift(UP * 2.0)
        opts = ["Resume", "Learn something", "Quit"]
        items = VGroup(*[Text(o, font=FONT, weight=BOLD, color=WHITE).scale(0.75) for o in opts])
        items.arrange(DOWN, buff=0.45).next_to(paused, DOWN, buff=0.7)
        hl = RoundedRectangle(width=5.6, height=0.8, corner_radius=0.15, fill_color=BLUE, fill_opacity=0.9,
                              stroke_width=0).move_to(items[0])
        self.add(hl, items)
        self.play(FadeIn(paused, shift=DOWN * 0.15), FadeIn(hl), FadeIn(items), run_time=0.3)
        self.wait(0.5)
        self.sfx("tick", gain=-8)
        self.play(hl.animate.move_to(items[1]), run_time=0.18)
        self.wait(0.5)
        self.sfx("pop", gain=-6)
        self.play(hl.animate.scale(1.06), run_time=0.08)
        self.play(hl.animate.scale(1 / 1.06), run_time=0.08)
        self.wait(0.2)
        self.sfx("whoosh", gain=-8)
        self.play(FadeOut(Group(paused, items, hl, dim, bg)), run_time=0.35)
