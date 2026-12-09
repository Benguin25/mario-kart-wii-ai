"""
Training curve overlay: real smoothed score (300-race average) and the real share of random moves,
drawn on a transparent background so it can sit on top of training footage.

Render:  manim -qh --frame_rate 30 --transparent curve.py ScoreCurve
Data:    ../data/curve.json (built from the run's BTR_MarioKart2000MExperiment.npy)
"""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style import *

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, "..", "data", "curve.json")))
MONO = "DejaVu Sans Mono"
SOFT = "#C9CDD6"
LILAC = "#A78BFA"  # lighter purple, readable on the dark panel


def Mono(text, size=22, color=SOFT, weight=NORMAL):
    return Text(text, font=MONO, weight=weight, color=color).scale(size / 48)


class ScoreCurve(FastScene):
    def construct(self):
        last = DATA["last_step"]
        x_max = np.ceil(last / 1e6)
        y_max = max(4, np.ceil(max(v for _, v in DATA["score"]) + 0.5))

        panel = RoundedRectangle(width=11.6, height=6.5, corner_radius=0.25, fill_color="#0E0F13",
                                 fill_opacity=0.82, stroke_width=0).move_to(DOWN * 0.25)
        ax = Axes(x_range=[0, x_max, 1], y_range=[0, y_max, 1], x_length=9.4, y_length=4.2,
                  axis_config={"color": SOFT, "stroke_width": 2, "include_ticks": True, "tick_size": 0.06,
                               "include_tip": False}).move_to(panel).shift(UP * 0.05 + LEFT * 0.2)
        right = Axes(x_range=[0, x_max, 1], y_range=[0, 100, 25], x_length=9.4, y_length=4.2,
                     axis_config={"color": SOFT, "stroke_width": 0, "include_tip": False}).move_to(ax)

        x_labels = VGroup(*[Mono(f"{int(v)}M" if v else "0", 18).next_to(ax.c2p(v, 0), DOWN, buff=0.15)
                            for v in range(int(x_max) + 1)])
        y_labels = VGroup(*[Mono(str(int(v)), 18).next_to(ax.c2p(0, v), LEFT, buff=0.15)
                            for v in range(0, int(y_max) + 1)])
        r_labels = VGroup(*[Mono(f"{v}%", 18, color=LILAC).next_to(right.c2p(x_max, v), RIGHT, buff=0.15)
                            for v in (0, 50, 100)])
        x_title = Mono("training steps", 18).next_to(x_labels, DOWN, buff=0.15)
        t1 = Mono("avg score", 20, color=BLUE, weight=BOLD)
        t2 = Mono("random moves", 20, color=LILAC, weight=BOLD)
        legend = VGroup(VGroup(Line(ORIGIN, RIGHT * 0.4, color=BLUE, stroke_width=5), t1).arrange(RIGHT, buff=0.15),
                        VGroup(DashedLine(ORIGIN, RIGHT * 0.4, color=LILAC, stroke_width=4), t2)
                        .arrange(RIGHT, buff=0.15)).arrange(RIGHT, buff=0.6)
        legend.next_to(ax, UP, buff=0.3).align_to(ax, LEFT)

        score = VMobject(color=BLUE, stroke_width=5)
        score.set_points_as_corners([ax.c2p(x / 1e6, y) for x, y in DATA["score"]])
        rnd = VMobject(color=LILAC, stroke_width=4)
        rnd.set_points_as_corners([right.c2p(x / 1e6, e * 100) for x, e in DATA["eps"]])
        rnd = DashedVMobject(rnd, num_dashes=60)

        self.sfx("whoosh", gain=-10)
        self.play(FadeIn(panel), Create(ax), FadeIn(x_labels), FadeIn(y_labels), FadeIn(r_labels),
                  FadeIn(x_title), FadeIn(legend), run_time=0.8)
        self.sfx("rush", gain=-10)
        self.play(Create(score), Create(rnd), run_time=7.0, rate_func=linear)

        end_s = DATA["score"][-1]
        end_e = DATA["eps"][-1]
        dot = Dot(ax.c2p(end_s[0] / 1e6, end_s[1]), color=BLUE, radius=0.09)
        val = Mono(f"{end_s[1]:.1f}", 26, color=BLUE, weight=BOLD).next_to(dot, UP + LEFT, buff=0.1)
        dot2 = Dot(right.c2p(end_e[0] / 1e6, end_e[1] * 100), color=LILAC, radius=0.08)
        val2 = Mono(f"{end_e[1] * 100:.0f}%", 24, color=LILAC, weight=BOLD).next_to(dot2, DOWN + LEFT, buff=0.1)
        self.sfx("ding", gain=-12)
        self.play(FadeIn(dot, scale=0.5), FadeIn(val), FadeIn(dot2, scale=0.5), FadeIn(val2), run_time=0.4)
        self.wait(2.0)
