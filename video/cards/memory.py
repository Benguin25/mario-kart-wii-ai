"""
Explainer 2: Reading the game's memory.
Real values: game ID bytes for RMCE01, the three base addresses per region from DolphinScript.py,
the speed pointer chain offsets, and readout values taken from the debug log of the actual run.

Render:  manim -qh --frame_rate 30 memory.py Memory
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from style import *

MONO = "DejaVu Sans Mono"
PANEL = "#1B1B1F"


def M(text, size=26, color=WHITE, weight=NORMAL):
    return Text(text, font=MONO, weight=weight, color=color).scale(size / 48)


class Memory(FastScene):
    def construct(self):
        self.add(pattern())

        # ---- title
        title = T("Reading the Game's Memory", size=60, weight=ULTRABOLD).to_edge(UP, buff=0.55)
        bar = Rectangle(width=title.width, height=0.11, fill_color=PURPLE, fill_opacity=1, stroke_width=0)
        bar.next_to(title, DOWN, buff=0.16)
        self.sfx("whoosh", gain=-6)
        self.play(FadeIn(title, shift=DOWN * 0.15), run_time=0.7)
        self.sfx("swish", gain=-8)
        self.play(GrowFromEdge(bar, LEFT), run_time=0.6)

        # ---- memory panel (left)
        panel = RoundedRectangle(width=5.9, height=4.5, corner_radius=0.25, fill_color=PANEL, fill_opacity=1,
                                 stroke_color=INK, stroke_width=4).move_to(LEFT * 3.75 + DOWN * 0.8)
        head = T("Wii memory", size=24, weight=BOLD, color=QUIET).next_to(panel, UP, buff=0.15).align_to(panel, LEFT)
        rows = VGroup()
        id_bytes = ["52", "4D", "43", "45", "30", "31", "00", "00"]
        for r in range(7):
            addr = M(f"8000 00{r * 8:02X}", size=22, color="#8A8A93")
            if r == 0:
                cells = [M(b, size=22) for b in id_bytes]
            else:
                cells = [M("··", size=22, color="#4A4A52") for _ in range(8)]
            bytes_row = VGroup(*cells).arrange(RIGHT, buff=0.16)
            rows.add(VGroup(addr, bytes_row).arrange(RIGHT, buff=0.4))
        rows.arrange(DOWN, buff=0.26, aligned_edge=LEFT)
        rows[1:].shift(DOWN * 0.22)
        rows.scale_to_fit_width(panel.width - 0.7).move_to(panel).shift(UP * 0.35)
        self.sfx("pop", gain=-6)
        self.play(FadeIn(panel, scale=0.95), FadeIn(head), run_time=0.5)
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.1) for r in rows], lag_ratio=0.08), run_time=0.9)
        self.wait(0.4)

        id_cells = rows[0][1][:6]
        hl = SurroundingRectangle(id_cells, color=BLUE, buff=0.08, corner_radius=0.08, stroke_width=4)
        ascii_row = VGroup()
        for c, cell in zip("RMCE01", id_cells):
            a = M(c, size=22, color=BLUE, weight=BOLD).scale_to_fit_height(cell.height)
            a.next_to(cell, DOWN, buff=0.13)
            ascii_row.add(a)
        self.sfx("tick", gain=-6)
        self.play(Create(hl), run_time=0.4)
        self.play(LaggedStart(*[FadeIn(a, shift=UP * 0.08) for a in ascii_row], lag_ratio=0.1), run_time=0.6)
        id_chip = chip("Game ID: RMCE01 = North America", color=BLUE, size=22)
        id_chip.next_to(panel.get_bottom(), UP, buff=0.3)
        self.sfx("ding", gain=-9)
        self.play(FadeIn(id_chip, shift=UP * 0.1), run_time=0.45)
        self.wait(0.8)

        # ---- address table (right)
        names = ["Race info", "Players", "Items"]
        eu = ["809BD730", "809C18F8", "809C3618"]
        na = ["809B8F70", "809BD110", "809BEE20"]
        grid = VGroup()
        hdr = [T("", size=22), T("Europe", size=22, weight=BOLD, color=QUIET),
               T("North America", size=22, weight=BOLD, color=QUIET)]
        grid.add(*hdr)
        eu_cells, na_cells, name_cells = VGroup(), VGroup(), VGroup()
        for n, e, a in zip(names, eu, na):
            nm = T(n, size=24, weight=SEMIBOLD)
            ec = M(e, size=24, color=INK)
            ac = M(a, size=24, color=INK)
            name_cells.add(nm); eu_cells.add(ec); na_cells.add(ac)
            grid.add(nm, ec, ac)
        grid.arrange_in_grid(rows=4, cols=3, buff=(0.55, 0.42), col_alignments="lcc")
        grid.scale_to_fit_width(min(grid.width, 6.0)).move_to(RIGHT * 3.6 + DOWN * 0.7)
        rule = Line(grid.get_left() + LEFT * 0.1, grid.get_right() + RIGHT * 0.1, color=QUIET, stroke_width=2)
        rule.set_y((hdr[1].get_bottom()[1] + name_cells[0].get_top()[1]) / 2)
        tbl_title = T("Where the numbers live", size=24, weight=BOLD, color=QUIET)
        tbl_title.next_to(grid, UP, buff=0.35).align_to(grid, LEFT)
        self.sfx("whoosh", gain=-9)
        self.play(FadeIn(tbl_title), *[FadeIn(h) for h in hdr], Create(rule), run_time=0.5)
        self.play(LaggedStart(*[FadeIn(m, shift=LEFT * 0.08) for m in grid[3:]], lag_ratio=0.05), run_time=0.8)
        self.wait(0.4)

        cross = VGroup(*[Line(c.get_left() + LEFT * 0.06, c.get_right() + RIGHT * 0.06, color=BAD, stroke_width=4)
                         for c in eu_cells])
        na_box = SurroundingRectangle(na_cells, color=BLUE, buff=0.16, corner_radius=0.12, stroke_width=4)
        na_fill = na_box.copy().set_fill(BLUE, opacity=0.1).set_stroke(width=0)
        link = CurvedArrow(id_chip.get_right() + RIGHT * 0.05, na_box.get_bottom() + DOWN * 0.05, angle=PI / 3,
                           color=BLUE, stroke_width=5, tip_length=0.22)
        self.play(eu_cells.animate.set_opacity(0.35), Create(cross), run_time=0.5)
        self.sfx("whoosh", gain=-9)
        self.play(Create(link), run_time=0.6)
        self.sfx("pop", gain=-7)
        self.play(FadeIn(na_fill), Create(na_box), na_cells.animate.set_color(BLUE), run_time=0.5)
        self.wait(1.0)

        # ---- clear the stage for the pointer chain
        everything = VGroup(panel, head, rows, hl, ascii_row, id_chip, grid, rule, tbl_title, cross, na_box,
                            na_fill, link)
        self.sfx("swish", gain=-9)
        self.play(FadeOut(everything, shift=DOWN * 0.2), run_time=0.5)

        steps = ["Players  809BD110", "+20", "+0", "+0", "+28", "+20"]
        chips = VGroup(*[chip(st, color=BLUE if i == 0 else PURPLE, size=26) for i, st in enumerate(steps)])
        chips.arrange(RIGHT, buff=0.55).move_to(UP * 0.1)
        chips.scale_to_fit_width(min(chips.width, 12.6))
        arrows = VGroup(*[Arrow(a.get_right(), b.get_left(), buff=0.06, color=PURPLE, stroke_width=5,
                                max_tip_length_to_length_ratio=0.4) for a, b in zip(chips[:-1], chips[1:])])
        chain_lbl = T("Following the pointers to the kart's speed", size=30, weight=BOLD, color=INK)
        chain_lbl.next_to(chips, UP, buff=0.5)
        self.play(FadeIn(chain_lbl, shift=DOWN * 0.1), run_time=0.4)
        for i, c in enumerate(chips):
            self.sfx("tick", gain=-9)
            anims = [FadeIn(c, scale=0.85)]
            if i > 0:
                anims.append(GrowArrow(arrows[i - 1]))
            self.play(*anims, run_time=0.25)
        self.wait(0.3)

        # ---- live readouts: unreadable, then real values from the run's debug log
        labels = ["speed", "lap", "position"]
        real = ["91.03", "2", "5"]
        readouts = VGroup()
        finals = []
        for lab, val in zip(labels, real):
            l = T(lab, size=30, weight=SEMIBOLD, color=QUIET)
            v = M(val, size=40, color=GOOD, weight=BOLD)
            readouts.add(VGroup(l, v).arrange(RIGHT, buff=0.25))
        readouts.arrange(RIGHT, buff=1.1).next_to(chips, DOWN, buff=1.0)
        placeholders = VGroup()
        for grp in readouts:
            q = M("??", size=40, color=BAD, weight=BOLD).move_to(grp[1], aligned_edge=LEFT)
            placeholders.add(q)
        box = SurroundingRectangle(readouts, color=INK, buff=0.35, corner_radius=0.2, stroke_width=3,
                                   fill_color=WHITE, fill_opacity=0.85)
        self.play(FadeIn(box), *[FadeIn(g[0], shift=UP * 0.1) for g in readouts], FadeIn(placeholders), run_time=0.4)
        self.wait(0.4)
        swaps = [ReplacementTransform(q, g[1]) for q, g in zip(placeholders, readouts)]
        self.sfx("ding", gain=-8)
        self.play(*swaps, run_time=0.5)
        self.wait(2.0)
