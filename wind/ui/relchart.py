"""Dynamic relationship chart of a subquestion.

  inputs     -> squares, each with its own colour
  equations  -> rectangles; inside the equation every input has the colour of its square
  results    -> circles (outputs of the equations)
Dashed arrows run from the inputs to the equations, from an equation to its result and from a
result to the equations that use it. The dashes move (can be switched off) to show the flow."""
import re
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from . import theme
from ..core import qspec

GREEK = {"alpha": "α", "beta": "β", "lambda": "λ", "rho": "ρ", "pi": "π", "eta": "η", "epsilon": "ε",
         "Omega": "Ω", "Delta": "Δ", "theta": "θ", "nu": "ν", "sqrt": "√", "sum": "Σ"}
_GREEK_RE = re.compile(r"(?<![A-Za-z0-9])(" + "|".join(GREEK) + r")(?![A-Za-z0-9])")
DASH = (6, 4)
PERIOD = sum(DASH)


def pretty(s):
    s = _GREEK_RE.sub(lambda m: GREEK[m.group(1)], s)
    return (s.replace(" x ", " × ").replace("^2", "²").replace("^3", "³").replace("<=", "≤")
            .replace(">=", "≥"))


def find_syms(text, syms):
    """Non-overlapping occurrences (start, end, sym) of the symbols in text, longest symbols first."""
    taken, out = [False] * len(text), []
    for sym in sorted(set(syms), key=len, reverse=True):
        for m in re.finditer(re.escape(sym), text):
            a, b = m.start(), m.end()
            if a > 0 and (text[a - 1].isalnum() or text[a - 1] == "_"):
                continue
            if b < len(text) and (text[b].isalnum() or text[b] == "_"):
                continue
            if any(taken[a:b]):
                continue
            taken[a:b] = [True] * (b - a)
            out.append((a, b, sym))
    return sorted(out)


def build_graph(sub):
    """Nodes and edges of a subquestion: inputs (ordered, unique), equations with their dependencies."""
    inputs = []
    for it in sub["inputs"]:
        if it["sym"] not in [i["sym"] for i in inputs]:
            inputs.append(it)
    in_syms = [i["sym"] for i in inputs]
    eqs, outs = [], []
    for e in sub["eqs"]:
        f = e["formula"]
        k = f.find("=")
        rhs_start = k + 1 if k >= 0 and f[k - 1:k] not in "<>" else 0
        known = in_syms + [o for o in outs if o != e["out"]]
        deps = []
        for a, _b, sym in find_syms(f, known + [e["out"]]):
            if a >= rhs_start and sym != e["out"] and sym not in deps:
                deps.append(sym)
        eqs.append(dict(formula=f, out=e["out"], deps=deps))
        outs.append(e["out"])
    return inputs, eqs


class RelChart(ttk.Frame):
    def __init__(self, parent, style="Card.TFrame"):
        super().__init__(parent, style=style)
        self.cv = tk.Canvas(self, background=theme.SURFACE, highlightthickness=0, borderwidth=0)
        sb = ttk.Scrollbar(self, command=self.cv.yview)
        self.cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.cv.pack(side="left", fill="both", expand=True)
        self.tip = ttk.Label(parent, text="", style="CardMuted.TLabel")
        self.animate = tk.BooleanVar(value=True)
        self._spec = None
        self._k = 0
        self.cv.bind("<Configure>", lambda e: self._draw())
        self.cv.bind("<MouseWheel>", lambda e: self.cv.yview_scroll(-1 if e.delta > 0 else 1, "units"))
        self.after(60, self._tick)

    # ------------------------------------------------------------ public
    def show(self, sub, P, r):
        self._spec = (sub, P, r)
        self._draw()

    # ------------------------------------------------------------ animation
    def _tick(self):
        try:
            if self.animate.get() and self.cv.winfo_ismapped():
                self._k = (self._k + 1) % PERIOD
                self.cv.itemconfigure("flow", dashoffset=PERIOD - self._k)    # dashes run toward the arrowhead
            self.after(70, self._tick)
        except tk.TclError:
            pass

    # ------------------------------------------------------------ drawing
    def _draw(self):
        cv = self.cv
        cv.delete("all")
        if not self._spec:
            return
        sub, P, r = self._spec
        W = max(cv.winfo_width(), 400)
        H = max(cv.winfo_height(), 200)
        inputs, eqs = build_graph(sub)
        colour = {it["sym"]: theme.VAR_COLOURS[i % len(theme.VAR_COLOURS)] for i, it in enumerate(inputs)}
        outs = {e["out"] for e in eqs}
        f_sym = tkfont.Font(family=theme.BODY, size=11, weight="bold")
        f_eq = tkfont.Font(family=theme.BODY, size=11)
        f_eqb = tkfont.Font(family=theme.BODY, size=11, weight="bold")
        f_val = tkfont.Font(family=theme.BODY, size=10)
        res_val = {}
        for it in sub["results"]:
            if it["sym"] and it["sym"] not in res_val:
                res_val[it["sym"]] = qspec.show(qspec.result_value(it, P, r), it["unit"])

        # ---- geometry
        m = 14
        n_cols = 1
        # one column of inputs: the chart scrolls when they do not fit (several columns crossed the arrows)
        col_w = 84
        x_in = m + 58                                   # centre of the first column of input squares
        x_last = x_in + (n_cols - 1) * col_w
        circ_r = {e["out"]: max(20, f_sym.measure(pretty(e["out"])) / 2 + 8) for e in eqs}
        rmax = max(circ_r.values(), default=24)
        x_c = W - m - max(rmax, 62)                     # centre of the result circles
        x_r0, x_r1 = x_last + 92, x_c - rmax - 34         # room of the equation rectangles
        if x_r1 - x_r0 < 160:
            x_r1 = x_r0 + 160

        # equations: lay the coloured pieces out in lines that fit the room
        eq_boxes = []
        for e in eqs:
            known = list(colour) + list(outs)
            pieces, pos = [], 0
            for a, b, sym in find_syms(e["formula"], known):
                if a > pos:
                    pieces.append((e["formula"][pos:a], None))
                pieces.append((e["formula"][a:b], sym))
                pos = b
            if pos < len(e["formula"]):
                pieces.append((e["formula"][pos:], None))
            words = []
            for txt, sym in pieces:
                for w in re.split(r"(\s+)", pretty(txt)):
                    if w:
                        words.append((w, sym))
            maxw = x_r1 - x_r0 - 24
            lines, line, lw = [], [], 0
            for w, sym in words:
                fnt = f_eqb if sym else f_eq
                ww = fnt.measure(w)
                if line and lw + ww > maxw and not w.isspace():
                    lines.append(line)
                    line, lw = [], 0
                if not line and w.isspace():
                    continue
                line.append((w, sym, ww))
                lw += ww
            if line:
                lines.append(line)
            width = max(sum(p[2] for p in ln) for ln in lines) + 24 if lines else 100
            lh = f_eq.metrics("linespace") + 2
            eq_boxes.append(dict(e=e, lines=lines, w=width, h=len(lines) * lh + 16, lh=lh))

        # ---- vertical placement
        sq = {it["sym"]: max(36, f_sym.measure(pretty(it["sym"])) + 12) for it in inputs}
        in_slot = max(sq.values(), default=36) + 24
        eq_slot = max([b["h"] for b in eq_boxes] + [2 * rmax]) + 26
        per_col = -(-len(inputs) // n_cols) if inputs else 0
        need = max(per_col * in_slot, len(eq_boxes) * eq_slot) + 2 * m
        Ht = max(H, need)
        cv.configure(scrollregion=(0, 0, W, Ht))

        def ys(n, slot):
            if n == 0:
                return []
            gap = (Ht - 2 * m) / n
            return [m + gap * (i + 0.5) for i in range(n)]

        pos_in, xpos = {}, {}
        for c in range(n_cols):
            col = inputs[c * per_col:(c + 1) * per_col]
            for it, y in zip(col, ys(len(col), in_slot)):
                pos_in[it["sym"]], xpos[it["sym"]] = y, x_in + c * col_w
        y_eq = ys(len(eq_boxes), eq_slot)
        xm = (x_r0 + x_r1) / 2

        # ---- arrows first (under the shapes)
        rect_of = {}
        for b, y in zip(eq_boxes, y_eq):
            rect_of[b["e"]["out"]] = (xm - b["w"] / 2, y - b["h"] / 2, xm + b["w"] / 2, y + b["h"] / 2)
        circle_of = {b["e"]["out"]: (x_c, y) for b, y in zip(eq_boxes, y_eq)}
        for b, y in zip(eq_boxes, y_eq):
            x0, y0, x1, y1 = rect_of[b["e"]["out"]]
            n_up = 0
            for dep in b["e"]["deps"]:
                if dep in pos_in:
                    sx, sy = xpos[dep] + sq[dep] / 2, pos_in[dep]
                    dx = (x0 - sx) / 2
                    cv.create_line(sx + 2, sy, sx + dx, sy, x0 - dx, y, x0 - 2, y, smooth=True, width=1.6,
                                   fill=colour[dep], dash=DASH, arrow="last", arrowshape=(9, 10, 4), tags="flow")
                elif dep in circle_of:                      # result of another equation
                    cx, cy = circle_of[dep]
                    rr = circ_r[dep]
                    tx = x1 - 18 - 14 * n_up
                    n_up += 1
                    if cy < y:
                        pts = (cx, cy + rr + 2, cx, (cy + rr + y0) / 2, tx, (cy + rr + y0) / 2, tx, y0 - 2)
                    else:
                        pts = (cx, cy - rr - 2, cx, (cy - rr + y1) / 2, tx, (cy - rr + y1) / 2, tx, y1 + 2)
                    cv.create_line(*pts, smooth=True, width=1.4, fill=theme.TEXT_2, dash=DASH, arrow="last",
                                   arrowshape=(9, 10, 4), tags="flow")
            cx, cy = circle_of[b["e"]["out"]]
            cv.create_line(x1 + 2, y, cx - circ_r[b["e"]["out"]] - 2, cy, width=1.6, fill=theme.TEXT, dash=DASH,
                           arrow="last", arrowshape=(9, 10, 4), tags="flow")

        # ---- input squares
        for it in inputs:
            s, y, c = sq[it["sym"]], pos_in[it["sym"]], colour[it["sym"]]
            x_in = xpos[it["sym"]]
            tag = f"in_{id(it)}"
            cv.create_rectangle(x_in - s / 2, y - s / 2, x_in + s / 2, y + s / 2, fill=theme.GROUND, outline=c,
                                width=2, tags=(tag,))
            cv.create_text(x_in, y, text=pretty(it["sym"]), font=f_sym, fill=c, tags=(tag,))
            label, val, unit = qspec.input_value(it, P, r)
            v = qspec.show(val, unit)
            cv.create_text(x_in, y + s / 2 + 8, text=v if len(v) <= 14 else v[:13] + "…", font=f_val,
                           fill=theme.TEXT_2, tags=(tag,))
            self._hover(tag, f"input {pretty(it['sym'])}: {label} = {v}")

        # ---- equation rectangles
        for b, y in zip(eq_boxes, y_eq):
            x0, y0, x1, y1 = rect_of[b["e"]["out"]]
            tag = f"eq_{id(b)}"
            cv.create_rectangle(x0, y0, x1, y1, fill=theme.GROUND, outline=theme.TEXT_2, width=1.2, tags=(tag,))
            ty = y0 + 8 + b["lh"] / 2
            for ln in b["lines"]:
                tx = x0 + 12
                for w, sym, ww in ln:
                    if sym in colour:
                        fill, fnt = colour[sym], f_eqb
                    elif sym:
                        fill, fnt = theme.TEXT, f_eqb
                    else:
                        fill, fnt = theme.TEXT, f_eq
                    cv.create_text(tx, ty, text=w, font=fnt, fill=fill, anchor="w", tags=(tag,))
                    tx += ww
                ty += b["lh"]
            self._hover(tag, "equation: " + pretty(b["e"]["formula"]))

        # ---- result circles
        for b, y in zip(eq_boxes, y_eq):
            o = b["e"]["out"]
            rr = circ_r[o]
            tag = f"out_{id(b)}"
            cv.create_oval(x_c - rr, y - rr, x_c + rr, y + rr, fill=theme.ACTION, outline=theme.ACTION, tags=(tag,))
            cv.create_text(x_c, y, text=pretty(o), font=f_sym, fill=theme.ACTION_TEXT, tags=(tag,))
            v = res_val.get(o, "")
            if v:
                cv.create_text(x_c, y + rr + 9, text=v if len(v) <= 24 else v[:23] + "…", font=f_val,
                               fill=theme.TEXT_2, tags=(tag,))
            self._hover(tag, f"result {pretty(o)}" + (f" = {v}" if v else ""))
        if not eqs:
            cv.create_text(W / 2, Ht / 2, text="No equation in this subquestion: it is answered from earlier "
                                               "results and the comments.", font=f_eq, fill=theme.MUTED)

    def _hover(self, tag, text):
        self.cv.tag_bind(tag, "<Enter>", lambda e: self.tip.configure(text=text))
        self.cv.tag_bind(tag, "<Leave>", lambda e: self.tip.configure(text=""))
