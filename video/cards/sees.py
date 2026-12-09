"""
Explainer 3: What the AI sees.
Uses real frames from the training run, processed exactly like DolphinScript.py:
greyscale -> resize to 140x75 -> max of the last 2 frames in each group of 4 -> stack of 4.

Render:  manim -qh --frame_rate 30 sees.py Sees
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style import *

IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sees") + os.sep
DARK = "#0E0F13"
LINE = "#23252D"
SOFT = "#9AA0AE"
MONO = "DejaVu Sans Mono"

config.background_color = DARK


def W(text, size=30, weight=BOLD, color=WHITE):
    return Text(text, font=FONT, weight=weight, color=color).scale(size / 48)


def Mono(text, size=22, color=SOFT, weight=NORMAL):
    return Text(text, font=MONO, weight=weight, color=color).scale(size / 48)


def img(name, width, nearest=False):
    m = ImageMobject(IMG + name)
    if nearest:
        m.set_resampling_algorithm(RESAMPLING_ALGORITHMS["nearest"])
    m.width = width
    return m


def frame_box(m, color=SOFT, width=2):
    return SurroundingRectangle(m, buff=0, color=color, stroke_width=width)


class Sees(FastScene):
    def construct(self):
        # faint grid background (different look from the light cards)
        grid = VGroup(*[Line([x, -4.5, 0], [x, 4.5, 0], color=LINE, stroke_width=1) for x in np.arange(-7.5, 7.6, 0.75)],
                      *[Line([-8, y, 0], [8, y, 0], color=LINE, stroke_width=1) for y in np.arange(-4.5, 4.6, 0.75)])
        self.add(grid)

        kicker_bar = Rectangle(width=0.12, height=0.62, fill_color=BLUE, fill_opacity=1, stroke_width=0)
        kicker = W("What the AI sees", size=46, weight=ULTRABOLD)
        head = VGroup(kicker_bar, kicker).arrange(RIGHT, buff=0.25).to_corner(UL, buff=0.55)
        self.sfx("whoosh", gain=-8)
        self.play(FadeIn(head, shift=RIGHT * 0.2), run_time=0.6)

        # ---- 1. the raw game frame
        raw = img("raw.png", 7.6).move_to(DOWN * 0.25)
        raw_box = frame_box(raw)
        cap = Mono("what the game draws  ·  832 × 456  ·  full colour").next_to(raw, DOWN, buff=0.25)
        self.play(FadeIn(raw, scale=0.96), Create(raw_box), run_time=0.6)
        self.play(FadeIn(cap, shift=UP * 0.1), run_time=0.4)
        self.wait(1.2)

        # ---- 2. greyscale
        grey = img("grey.png", 7.6).move_to(raw)
        cap2 = Mono("colour removed").next_to(raw, DOWN, buff=0.25)
        self.sfx("swish", gain=-10)
        self.play(FadeIn(grey), FadeOut(raw), Transform(cap, cap2), run_time=0.7)
        self.wait(0.9)

        # ---- 3. shrink to 140 x 75 (shown pixelated)
        small_big = img("small.png", 7.6, nearest=True).move_to(raw)
        self.sfx("pop", gain=-8)
        self.play(FadeIn(small_big), FadeOut(grey), run_time=0.5)
        small = small_big.copy()
        target_w = 5.6
        small_target = img("small.png", target_w, nearest=True).move_to(LEFT * 2.9 + DOWN * 0.25)
        cap3 = Mono("140 × 75 pixels = 10,500 numbers", size=20, color=WHITE).next_to(small_target, DOWN, buff=0.25)
        self.play(small_big.animate.become(small_target), raw_box.animate.become(frame_box(small_target)),
                  Transform(cap, cap3), run_time=0.8)
        self.wait(0.4)

        # zoom into a real 4x6 patch of pixel values (rows 30-33, cols 60-65 of the actual image)
        from PIL import Image as _I
        _arr = np.asarray(_I.open(IMG + "small.png"))
        patch = _arr[30:34, 60:66].tolist()
        px = small_target.width / 140
        corner = small_target.get_corner(UL) + RIGHT * 60 * px + DOWN * 30 * px
        marker = Rectangle(width=6 * px, height=4 * px, color=BLUE, stroke_width=3).move_to(
            corner + RIGHT * 3 * px + DOWN * 2 * px)
        cells = VGroup()
        for r, row in enumerate(patch):
            for c, v in enumerate(row):
                sq = Square(0.78, fill_color=interpolate_color(ManimColor("#000000"), ManimColor("#FFFFFF"), v / 255),
                            fill_opacity=1, stroke_color=DARK, stroke_width=2)
                sq.move_to([c * 0.8, -r * 0.8, 0])
                t = Mono(str(v), size=20, color=BLACK if v > 128 else WHITE, weight=BOLD).move_to(sq)
                cells.add(VGroup(sq, t))
        cells.move_to(RIGHT * 3.75 + DOWN * 0.25)
        zoom_lines = VGroup(Line(marker.get_corner(UR), cells.get_corner(UL), color=BLUE, stroke_width=2),
                            Line(marker.get_corner(DR), cells.get_corner(DL), color=BLUE, stroke_width=2))
        cells_cap = Mono("each one is a brightness from 0 to 255", size=19).next_to(cells, DOWN, buff=0.3)
        self.sfx("tick", gain=-8)
        self.play(Create(marker), run_time=0.3)
        self.play(Create(zoom_lines), LaggedStart(*[FadeIn(c, scale=0.8) for c in cells], lag_ratio=0.03),
                  run_time=0.9)
        self.play(FadeIn(cells_cap, shift=UP * 0.1), run_time=0.4)
        self.wait(1.4)

        # ---- 4. the stack of four frames
        self.sfx("swish", gain=-10)
        self.play(FadeOut(VGroup(cells, zoom_lines, marker, cells_cap, raw_box, cap)), FadeOut(small_big),
                  run_time=0.5)
        frames = Group()
        boxes = VGroup()
        for i in range(4):
            f = img(f"stack_{i}.png", 4.4, nearest=True)
            f.move_to(LEFT * 3.6 + DOWN * 0.1 + RIGHT * 0.42 * i + DOWN * 0.42 * i)
            frames.add(f)
            boxes.add(frame_box(f, color=BLUE if i == 3 else SOFT, width=3 if i == 3 else 2))
        labels = VGroup(*[VMobject() for _ in range(3)], Mono("now", size=20, color=BLUE, weight=BOLD))
        labels[3].next_to(frames[3], DOWN, buff=0.12).align_to(frames[3], RIGHT)
        for i in range(4):
            self.sfx("tick", gain=-10)
            self.play(FadeIn(frames[i], shift=DOWN * 0.15), Create(boxes[i]), FadeIn(labels[i]), run_time=0.3)
        stack_cap = Mono("the last 4 frames, stacked, so it can see motion", size=21, color=WHITE)
        stack_cap.to_edge(DOWN, buff=0.6)
        self.play(FadeIn(stack_cap, shift=UP * 0.1), run_time=0.4)
        self.wait(0.6)

        # into the network
        net_box = RoundedRectangle(width=3.4, height=2.2, corner_radius=0.22, stroke_color=BLUE, stroke_width=4,
                                   fill_color=BLUE, fill_opacity=0.14).move_to(RIGHT * 4.3 + DOWN * 0.3)
        net_title = W("Neural network", size=30, weight=ULTRABOLD).move_to(net_box).shift(UP * 0.3)
        net_sub = Mono("picks the next move", size=20, color=SOFT).next_to(net_title, DOWN, buff=0.2)
        arrow = Arrow(frames.get_right() + RIGHT * 0.1, net_box.get_left(), buff=0.15, color=BLUE,
                      stroke_width=6, max_tip_length_to_length_ratio=0.15)
        self.sfx("whoosh", gain=-8)
        self.play(GrowArrow(arrow), run_time=0.5)
        self.sfx("shine", gain=-9)
        self.play(FadeIn(net_box, scale=0.92), FadeIn(net_title), FadeIn(net_sub), run_time=0.6)
        self.wait(2.0)
