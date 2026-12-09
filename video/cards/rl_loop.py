"""
Explainer card: Pause 1 - What reinforcement learning is.
Style: light grey patterned background, bold black title with purple underline,
purple = structure (arrows, labels), blue = the AI itself.

Render:  manim -qh rl_loop.py RLLoop
"""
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


# ---------- the two main boxes ----------
def agent_box():
    box = RoundedRectangle(width=3.4, height=2.6, corner_radius=0.25, stroke_color=BLUE, stroke_width=5,
                           fill_color=BLUE, fill_opacity=0.10)
    # tiny neural net inside
    layers = [3, 4, 2]
    xs = [-0.9, 0, 0.9]
    nodes = []
    for x, n in zip(xs, layers):
        col = [Dot([x, (i - (n - 1) / 2) * 0.42, 0], radius=0.11, color=INK) for i in range(n)]
        nodes.append(col)
    edges = VGroup()
    for a, b in zip(nodes[:-1], nodes[1:]):
        for d1 in a:
            for d2 in b:
                edges.add(Line(d1.get_center(), d2.get_center(), stroke_width=2.2, color=BLUE, stroke_opacity=0.8))
    net = VGroup(edges, *[d for col in nodes for d in col]).move_to(box.get_center()).shift(UP * 0.05)
    return VGroup(box, net)


def env_box():
    screen = RoundedRectangle(width=3.8, height=2.6, corner_radius=0.25, stroke_color=INK, stroke_width=5,
                              fill_color="#1B1B1F", fill_opacity=1)
    # simple stylised track
    road = VMobject(stroke_color="#8A8A93", stroke_width=26)
    road.set_points_smoothly([[-1.5, -0.95, 0], [-0.6, -0.5, 0], [0.2, -0.65, 0], [0.9, -0.2, 0],
                              [0.6, 0.45, 0], [-0.4, 0.55, 0], [-1.2, 0.85, 0]])
    centre = DashedVMobject(road.copy().set_stroke(color=WHITE, width=2.5), num_dashes=22)
    kart = Triangle(color=BLUE, fill_color=BLUE, fill_opacity=1, stroke_width=0).scale(0.13)
    kart.rotate(-PI / 2.6).move_to(road.point_from_proportion(0.18))
    g = VGroup(screen, road, centre, kart)
    road.move_to(screen.get_center())
    centre.move_to(road.get_center())
    kart.move_to(road.point_from_proportion(0.18))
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


class RLLoop(FastScene):
    def construct(self):
        self.add(pattern())

        # ---- title (0-2s)
        title = T("Reinforcement Learning", size=64, weight=ULTRABOLD).to_edge(UP, buff=0.55)
        bar = Rectangle(width=title.width, height=0.11, fill_color=PURPLE, fill_opacity=1, stroke_width=0)
        bar.next_to(title, DOWN, buff=0.16)
        self.sfx("whoosh", gain=-6)
        self.play(FadeIn(title, shift=DOWN * 0.15), run_time=0.7)
        self.sfx("swish", gain=-8)
        self.play(GrowFromEdge(bar, LEFT), run_time=0.6)
        self.wait(0.6)

        # ---- agent (2-5s)
        agent = agent_box().move_to(LEFT * 4.55 + DOWN * 0.35)
        agent_lbl = T("Agent", size=40, weight=ULTRABOLD).next_to(agent, DOWN, buff=0.3)
        agent_sub = T("the AI", size=26, weight=MEDIUM, color=BLUE).next_to(agent_lbl, DOWN, buff=0.1)
        self.sfx("pop", gain=-6)
        self.play(FadeIn(agent[0], scale=0.9), run_time=0.5)
        self.play(LaggedStart(*[Create(m) for m in agent[1]], lag_ratio=0.02), run_time=1.0)
        self.play(FadeIn(agent_lbl, shift=UP * 0.1), FadeIn(agent_sub, shift=UP * 0.1), run_time=0.5)
        self.wait(0.8)

        # ---- environment (5-8s)
        env = env_box().move_to(RIGHT * 4.55 + DOWN * 0.35)
        env_lbl = T("Environment", size=40, weight=ULTRABOLD).next_to(env, DOWN, buff=0.3)
        env_sub = T("the game", size=26, weight=MEDIUM, color=QUIET).next_to(env_lbl, DOWN, buff=0.1)
        self.sfx("pop", gain=-6)
        self.play(FadeIn(env[0], scale=0.9), run_time=0.5)
        self.play(Create(env[1]), FadeIn(env[2]), run_time=0.9)
        self.play(FadeIn(env[3], scale=0.5), FadeIn(env_lbl, shift=UP * 0.1), FadeIn(env_sub, shift=UP * 0.1),
                  run_time=0.5)
        self.wait(0.9)

        # ---- action arrow (8-11s)
        top_y = agent.get_top()[1] - 0.45
        act_arrow = CurvedArrow(agent[0].get_right() + UP * 0.75, env[0].get_left() + UP * 0.75,
                                angle=-PI / 5, color=PURPLE, stroke_width=7, tip_length=0.3)
        act_lbl = T("Action", size=34, weight=ULTRABOLD, color=PURPLE).next_to(act_arrow, UP, buff=0.15)
        act_chip = chip("40 moves: steer × drift × trick × item", size=22).next_to(act_lbl, UP, buff=0.12)
        self.sfx("whoosh", gain=-8)
        self.play(Create(act_arrow), run_time=0.8)
        self.play(FadeIn(act_lbl, shift=DOWN * 0.1), run_time=0.4)
        self.sfx("pop", gain=-9)
        self.play(FadeIn(act_chip, scale=0.85), run_time=0.4)
        self.wait(1.2)

        # ---- state + reward arrow back (11-15s)
        ret_arrow = CurvedArrow(env[0].get_left() + DOWN * 0.75, agent[0].get_right() + DOWN * 0.75,
                                angle=-PI / 5, color=PURPLE, stroke_width=7, tip_length=0.3)
        state_lbl = T("State", size=34, weight=ULTRABOLD, color=PURPLE)
        plus = T("+", size=34, weight=ULTRABOLD, color=QUIET)
        reward_lbl = T("Reward", size=34, weight=ULTRABOLD, color=PURPLE)
        back = VGroup(state_lbl, plus, reward_lbl).arrange(RIGHT, buff=0.2).next_to(ret_arrow, DOWN, buff=0.15)
        back.set_x(0)
        state_sub = T("what it sees", size=22, weight=MEDIUM, color=QUIET)
        dot_sep = T("·", size=22, weight=MEDIUM, color=QUIET)
        reward_sub = T("how good that was", size=22, weight=MEDIUM, color=QUIET)
        VGroup(state_sub, dot_sep, reward_sub).arrange(RIGHT, buff=0.15).next_to(back, DOWN, buff=0.1).set_x(0)
        self.sfx("whoosh", gain=-8)
        self.play(Create(ret_arrow), run_time=0.8)
        self.play(FadeIn(state_lbl, shift=UP * 0.1), FadeIn(state_sub, shift=UP * 0.1), run_time=0.45)
        self.play(FadeIn(plus), FadeIn(dot_sep), FadeIn(reward_lbl, shift=UP * 0.1), FadeIn(reward_sub, shift=UP * 0.1),
                  run_time=0.45)

        # reward pops over the screen
        pop_good = chip("+1  checkpoint  (30 per race)", color=GOOD, size=26).move_to(env[0].get_top() + UP * 0.05)
        pop_good.align_to(env[0], RIGHT)
        self.sfx("ding", gain=-8)
        self.play(FadeIn(pop_good, shift=UP * 0.3, scale=0.8), run_time=0.4)
        self.wait(0.7)
        self.play(FadeOut(pop_good, shift=UP * 0.3), run_time=0.3)

        # ---- the loop repeats, faster and faster (15-24s)
        counter_lbl = T("Step", size=26, weight=SEMIBOLD, color=QUIET)
        tracker = ValueTracker(1)
        anchor = counter_lbl.copy().to_edge(DOWN, buff=0.45).shift(LEFT * 0.9)
        counter_lbl.move_to(anchor)
        counter = always_redraw(lambda: T(f"{int(round(tracker.get_value())):,}", size=34, weight=ULTRABOLD)
                                .next_to(counter_lbl, RIGHT, buff=0.25))
        counter_grp = VGroup(counter_lbl, counter)
        self.play(FadeIn(counter_lbl, shift=UP * 0.1), FadeIn(counter), run_time=0.4)

        pulse = Dot(radius=0.13, color=PURPLE)
        pops = [("+1  checkpoint", GOOD), ("-1  stuck", BAD), ("+1  checkpoint", GOOD), ("+6  finished 1st", GOOD)]
        speeds = [1.3, 1.0, 0.75, 0.55]
        values = [4, 8, 12, 16]
        for (txt, col), rt, v in zip(pops, speeds, values):
            p1 = pulse.copy()
            self.play(MoveAlongPath(p1, act_arrow), run_time=rt * 0.5, rate_func=linear)
            self.remove(p1)
            pop = chip(txt, color=col, size=24).move_to(env[0].get_top() + UP * 0.05)
            pop.align_to(env[0], RIGHT)
            p2 = pulse.copy()
            self.sfx("ding" if col == GOOD else "buzz", gain=-11)
            self.sfx("tick", gain=-10)
            self.play(FadeIn(pop, scale=0.8), MoveAlongPath(p2, ret_arrow),
                      tracker.animate.set_value(v), run_time=rt * 0.5, rate_func=linear)
            self.remove(pop, p2)
        # blur into millions
        self.sfx("rush", gain=-6)
        self.play(tracker.animate.set_value(6_000_000), run_time=2.2, rate_func=rush_into)
        self.wait(1.0)

        # ---- the policy (24-31s): clear the loop, spotlight the agent
        loop_parts = VGroup(act_arrow, act_lbl, act_chip, ret_arrow, back, state_sub, dot_sep, reward_sub,
                            env, env_lbl, env_sub)
        self.play(FadeOut(counter_lbl), FadeOut(counter),
                  loop_parts.animate.set_opacity(0.12), run_time=0.6)
        glow = agent[0].copy().set_fill(BLUE, opacity=0.22).set_stroke(BLUE, width=9)
        self.play(Transform(agent[0], glow), run_time=0.5)
        pol_title = T("Policy", size=44, weight=ULTRABOLD, color=BLUE)
        pol_text = T("what to do, for whatever it sees", size=30, weight=MEDIUM, color=INK)
        policy = VGroup(pol_title, pol_text).arrange(DOWN, buff=0.14)
        policy_bg = RoundedRectangle(width=policy.width + 0.8, height=policy.height + 0.55, corner_radius=0.22,
                                     fill_color=WHITE, fill_opacity=0.95, stroke_color=BLUE, stroke_width=4)
        card = VGroup(policy_bg, policy)
        policy.move_to(policy_bg)
        card.move_to(RIGHT * 2.2 + UP * 0.15)
        link = Arrow(agent[0].get_right(), policy_bg.get_left(), buff=0.12, color=BLUE, stroke_width=6,
                     max_tip_length_to_length_ratio=0.25)
        self.sfx("shine", gain=-7)
        self.play(GrowArrow(link), FadeIn(card, scale=0.9), run_time=0.7)
        self.wait(1.4)
        self.wait(1.5)
