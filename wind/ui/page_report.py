"""Report page: one question / subquestion at a time.

  top      Question  |  Subquestion  |  Go (calculates with the current inputs)
  left     (30 % wide, full height)  Inputs / Equations / Results / Comments
  right    (70 % wide)  Dynamic relationship chart (top half)  and  Plots and graphs (bottom half)

The questions are declared in wind/partN/questions.py. The comments are plain text files in
wind/ui/comments/<part>/Q<question>-<subquestion>.txt (lines starting with # are not shown)."""
import csv
import os
import re
import subprocess
import sys
import tkinter as tk
from tkinter import ttk, filedialog

import numpy as np

from . import theme
from .theme import Card
from .widgets import Plot, _formula
from .relchart import RelChart, pretty
from ..core import qspec

COMMENTS = os.path.join(os.path.dirname(__file__), "comments")
CUSTOM = "Custom X / Y"


def comment_path(part_key, q, s):
    return os.path.join(COMMENTS, part_key, qspec.comment_name(q, s))


def read_comment(path):
    try:
        with open(path, encoding="utf-8") as f:
            lines = [ln.rstrip("\n") for ln in f if not ln.startswith("#")]
        return "\n".join(lines).strip()
    except OSError:
        return ""


def _num(v):
    try:
        x = float(str(v).replace("★", "").replace(" ", "").strip())
        return x if np.isfinite(x) else None
    except ValueError:
        return None


class ReportPage:
    def __init__(self, parent, app):
        self.app = app
        self.part_key = None
        self.qi, self.si = 0, 0
        self.frame = ttk.Frame(parent, padding=(24, 10, 24, 6))

        # ---- top bar: question, subquestion, Go
        bar = ttk.Frame(self.frame)
        bar.pack(fill="x", pady=(0, 12))
        ttk.Label(bar, text="Report", style="H1.TLabel").pack(side="left", padx=(0, 18))
        self.q_btn = ttk.Menubutton(bar, text="Question")
        self.q_btn.pack(side="left")
        self.s_btn = ttk.Menubutton(bar, text="Subquestion")
        self.s_btn.pack(side="left", padx=8)
        ttk.Button(bar, text="Go", style="Go.TButton", command=self.go).pack(side="left")
        self.calc_lbl = ttk.Label(bar, text="", style="Muted.TLabel")
        self.calc_lbl.pack(side="left", padx=14)

        # ---- body: 30 % / 70 %, right side split in two halves
        body = ttk.Frame(self.frame)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=3, uniform="col")
        body.columnconfigure(1, weight=7, uniform="col")
        body.rowconfigure(0, weight=1, uniform="row")
        body.rowconfigure(1, weight=1, uniform="row")

        c1 = Card(body)
        c1.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0, 12))
        self._section1(c1.body)
        c2 = Card(body)
        c2.grid(row=0, column=1, sticky="nsew", pady=(0, 6))
        self._section2(c2.body)
        c3 = Card(body)
        c3.grid(row=1, column=1, sticky="nsew", pady=(6, 0))
        self._section3(c3.body)

    # ================================================================ section 1
    def _section1(self, f):
        self.s1_title = ttk.Label(f, text="", style="CardH2.TLabel")
        self.s1_title.pack(anchor="w")
        self.s1_text_lbl = ttk.Label(f, text="", style="Card.TLabel", wraplength=300, justify="left",
                                     foreground=theme.TEXT_2)
        self.s1_text_lbl.pack(anchor="w", fill="x", pady=(2, 8))
        self.s1_title.configure(wraplength=300, justify="left")
        f.bind("<Configure>", lambda e: (self.s1_text_lbl.configure(wraplength=max(120, e.width - 8)),
                                         self.s1_title.configure(wraplength=max(120, e.width - 8))))
        fr = ttk.Frame(f, style="Card.TFrame")
        fr.pack(fill="both", expand=True)
        t = tk.Text(fr, wrap="word", relief="flat", borderwidth=0, highlightthickness=0, padx=2, pady=0,
                    background=theme.SURFACE, foreground=theme.TEXT, font=theme.F["body"], cursor="arrow",
                    selectbackground=theme.SELECT, selectforeground=theme.TEXT, spacing1=2, spacing3=2)
        sb = ttk.Scrollbar(fr, command=t.yview)
        t.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        t.pack(side="left", fill="both", expand=True)
        t.tag_configure("sec", font=theme.F["h3"], spacing1=4, spacing3=4)
        t.tag_configure("rule", foreground=theme.MUTED, font=(theme.MONO, 11), spacing1=6, spacing3=6)
        t.tag_configure("label", foreground=theme.TEXT_2, font=theme.F["small"])
        t.tag_configure("val", font=theme.F["body_b"])
        t.tag_configure("muted", foreground=theme.MUTED, font=theme.F["small"])
        t.tag_configure("comment", foreground=theme.TEXT, lmargin1=0, lmargin2=0)
        t.tag_configure("f", foreground="#1f3864")
        self.s1 = t
        b = ttk.Frame(f, style="Card.TFrame")
        b.pack(fill="x", pady=(8, 0))
        ttk.Button(b, text="Open comment file", command=self.open_comment).pack(side="left")
        self.comment_lbl = ttk.Label(b, text="", style="CardMuted.TLabel")
        self.comment_lbl.pack(side="left", padx=8)

    def _fill_section1(self, q, sub, P, r):
        t = self.s1
        t.configure(state="normal")
        t.delete("1.0", "end")
        t.__dict__["_imgs"] = []
        self.s1_title.configure(text=f"{qspec.q_label(q)}.{self.si + 1}   {q['title']}")
        self.s1_text_lbl.configure(text=sub["text"])
        from .relchart import build_graph
        inputs, _eqs = build_graph(sub)
        colour = {it["sym"]: theme.VAR_COLOURS[i % len(theme.VAR_COLOURS)] for i, it in enumerate(inputs)}

        t.insert("end", "Inputs\n", "sec")
        for it in inputs:
            label, val, unit = qspec.input_value(it, P, r)
            tag = "sym_" + it["sym"]
            t.tag_configure(tag, foreground=colour[it["sym"]], font=theme.F["body_b"])
            t.insert("end", pretty(it["sym"]), tag)
            t.insert("end", f"   {label}\n", "label")
            t.insert("end", "      " + qspec.show(val, unit) + "\n", "val")
        if not inputs:
            t.insert("end", "none\n", "muted")

        t.insert("end", "------\n", "rule")
        t.insert("end", "Equations\n", "sec")
        for e in sub["eqs"]:
            _formula(t, e["formula"], size=10.5)
            t.insert("end", "\n")
        if not sub["eqs"]:
            t.insert("end", "none: answered from earlier results\n", "muted")

        t.insert("end", "------\n", "rule")
        t.insert("end", "Results\n", "sec")
        for it in sub["results"]:
            v = qspec.result_value(it, P, r)
            t.insert("end", it["label"] + "\n", "label")
            t.insert("end", "      " + qspec.show(v, it["unit"]) + "\n", "val")

        t.insert("end", "------\n", "rule")
        t.insert("end", "Comments\n", "sec")
        path = comment_path(self.app.part.KEY, q, self.si)
        txt = read_comment(path)
        if txt:
            t.insert("end", txt + "\n", "comment")
        else:
            t.insert("end", "No comment yet. Press 'Open comment file', write it and press Go.\n", "muted")
        self.comment_lbl.configure(text=os.path.relpath(path, os.path.dirname(os.path.dirname(COMMENTS))))
        t.configure(state="disabled")

    def open_comment(self):
        q, _sub = self.current()
        path = comment_path(self.app.part.KEY, q, self.si)
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"# {self.app.part.TITLE}, {qspec.q_label(q)}.{self.si + 1}\n")
        if sys.platform == "darwin":
            subprocess.Popen(["open", "-t", path])
        elif sys.platform == "win32":
            os.startfile(path)
        else:
            subprocess.Popen(["xdg-open", path])

    # ================================================================ section 2
    def _section2(self, f):
        head = ttk.Frame(f, style="Card.TFrame")
        head.pack(fill="x")
        ttk.Label(head, text="Dynamic relationship chart", style="CardH2.TLabel").pack(side="left")
        self.rel = RelChart(f)
        ttk.Checkbutton(head, text="Moving arrows", variable=self.rel.animate,
                        style="Card.TCheckbutton").pack(side="right")
        key = ttk.Frame(f, style="Card.TFrame")
        key.pack(fill="x", pady=(2, 6))
        ttk.Label(key, text="□ input     ▭ equation (inputs in their colour)     ● result     "
                            "- - ▸ relationship", style="CardMuted.TLabel").pack(side="left")
        self.rel.pack(fill="both", expand=True)
        self.rel.tip.pack(in_=f, fill="x", pady=(4, 0))

    # ================================================================ section 3
    def _section3(self, f):
        head = ttk.Frame(f, style="Card.TFrame")
        head.pack(fill="x")
        ttk.Label(head, text="Plots and graphs", style="CardH2.TLabel").pack(side="left")
        ttk.Button(head, text="Export CSV", command=self.export_csv).pack(side="right")
        ttk.Button(head, text="Export PNG", command=self.export_png).pack(side="right", padx=6)
        ctl = ttk.Frame(f, style="Card.TFrame")
        ctl.pack(fill="x", pady=(6, 6))
        self.chart_var = tk.StringVar()
        self.chart_cb = ttk.Combobox(ctl, textvariable=self.chart_var, state="readonly", width=28)
        self.chart_cb.pack(side="left")
        self.chart_cb.bind("<<ComboboxSelected>>", lambda e: self._chart_changed())
        self.xy = ttk.Frame(ctl, style="Card.TFrame")
        self.tab_var, self.x_var, self.y_var = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.tab_cb = ttk.Combobox(self.xy, textvariable=self.tab_var, state="readonly", width=24)
        self.tab_cb.pack(side="left", padx=(8, 0))
        self.tab_cb.bind("<<ComboboxSelected>>", lambda e: self._table_changed())
        for lab, var, attr in (("X", self.x_var, "x_cb"), ("Y", self.y_var, "y_cb")):
            ttk.Label(self.xy, text=lab, style="CardMuted.TLabel").pack(side="left", padx=(10, 4))
            cb = ttk.Combobox(self.xy, textvariable=var, state="readonly", width=13)
            cb.pack(side="left")
            cb.bind("<<ComboboxSelected>>", lambda e: self.draw_plot())
            setattr(self, attr, cb)
        self.pl = Plot(f, toolbar=False, style="Card.TFrame")
        self.pl.pack(fill="both", expand=True)

    def _tables(self, sub):
        """Tables offered for a custom plot: those of the subquestion first, then the others, then the inputs."""
        r = self.app.result
        names = [n for n in sub["tables"] if n in r["tables"]]
        names += [n for n in r["tables"] if n not in names]
        names += ["input: " + tb["title"] for tb in self.app.params.tables.values()]
        return names

    def _table_data(self, name):
        if name.startswith("input: "):
            for tb in self.app.params.tables.values():
                if "input: " + tb["title"] == name:
                    return [str(c) for c in tb["columns"]], tb["rows"]
            return [], []
        cols, rows = self.app.result["tables"].get(name, ([], []))
        return [str(c) for c in cols], rows

    def _numeric_cols(self, cols, rows):
        return [c for j, c in enumerate(cols) if rows and sum(_num(rw[j]) is not None for rw in rows if j < len(rw))
                >= max(2, len(rows) // 2)]

    def _setup_plot(self, sub):
        charts = [c for c in sub["charts"] if c in dict(self.app.part.CHARTS)]
        self.chart_cb["values"] = charts + [CUSTOM]
        self.chart_var.set(charts[0] if charts else CUSTOM)
        tabs = self._tables(sub)
        self.tab_cb["values"] = tabs
        self.tab_var.set(tabs[0] if tabs else "")
        self._table_changed(draw=False)
        self._chart_changed()

    def _chart_changed(self):
        if self.chart_var.get() == CUSTOM:
            self.xy.pack(side="left")
        else:
            self.xy.pack_forget()
        self.draw_plot()

    def _table_changed(self, draw=True):
        cols, rows = self._table_data(self.tab_var.get())
        num = self._numeric_cols(cols, rows)
        self.x_cb["values"] = num
        self.y_cb["values"] = num
        # x: a speed, ratio, radius or angle column when there is one; y: the last other numeric column
        xs = [c for c in num if re.match(r"^(v|v1|v_n|lambda|r/R|alpha|i)\b", c)]
        x = xs[0] if xs else (num[0] if num else "")
        ys = [c for c in num if c != x]
        self.x_var.set(x)
        self.y_var.set(ys[-1] if ys else x)
        if draw:
            self.draw_plot()

    def _xy(self):
        cols, rows = self._table_data(self.tab_var.get())
        if self.x_var.get() not in cols or self.y_var.get() not in cols:
            return None
        jx, jy = cols.index(self.x_var.get()), cols.index(self.y_var.get())
        pts = [(_num(rw[jx]), _num(rw[jy])) for rw in rows if max(jx, jy) < len(rw)]
        pts = [(x, y) for x, y in pts if x is not None and y is not None]
        return np.array(pts) if pts else None

    def draw_plot(self):
        fig = self.pl.fig
        fig.clear()
        r = self.app.result
        name = self.chart_var.get()
        try:
            if name == CUSTOM:
                ax = fig.add_subplot(1, 1, 1)
                d = self._xy()
                if d is None:
                    ax.text(0.5, 0.5, "choose a table and two numeric columns", ha="center", transform=ax.transAxes,
                            color=theme.MUTED)
                else:
                    ax.plot(d[:, 0], d[:, 1], "o-", ms=3.5, lw=1.4, color=theme.ACTION)
                    ax.set_xlabel(self.x_var.get())
                    ax.set_ylabel(self.y_var.get())
                    ax.set_title(f"{self.y_var.get()} against {self.x_var.get()}  ({self.tab_var.get()})", fontsize=9.5)
            elif r:
                dict(self.app.part.CHARTS)[name](fig, r)
        except Exception as e:
            fig.clear()
            fig.text(0.5, 0.5, f"Chart error: {e}", ha="center", color=theme.ERROR)
        self.pl.draw()

    def export_png(self):
        name = self.chart_var.get() if self.chart_var.get() != CUSTOM else f"{self.y_var.get()}_vs_{self.x_var.get()}"
        path = filedialog.asksaveasfilename(parent=self.frame, defaultextension=".png",
                                            initialfile="".join(ch if ch.isalnum() else "_" for ch in name) + ".png",
                                            filetypes=[("PNG image", "*.png")])
        if path:
            self.pl.fig.savefig(path, dpi=200, bbox_inches="tight")

    def plot_rows(self):
        """Data of the plot on screen: (series, x, y) rows read from the figure."""
        if self.chart_var.get() == CUSTOM:
            d = self._xy()
            return ["x: " + self.x_var.get(), "y: " + self.y_var.get()], [] if d is None else d.tolist()
        rows = []
        for k, ax in enumerate(self.pl.fig.axes):
            title = ax.get_title() or f"axes {k + 1}"
            for ln in ax.get_lines():
                lab = ln.get_label()
                if lab.startswith("_"):
                    lab = f"line {len(rows)}"
                for x, y in zip(np.atleast_1d(ln.get_xdata()), np.atleast_1d(ln.get_ydata())):
                    rows.append([title, lab, x, y])
            k_arrow = 0
            for t in ax.texts:                    # arrows drawn with annotate (velocity triangles)
                if getattr(t, "arrow_patch", None) is not None and getattr(t, "anncoords", "") == "data":
                    k_arrow += 1
                    (x0, y0), (x1, y1) = t.xyann, t.xy
                    rows += [[title, f"arrow {k_arrow} start", x0, y0], [title, f"arrow {k_arrow} end", x1, y1]]
            for c in ax.containers:
                lab = c.get_label() if hasattr(c, "get_label") else "bars"
                for p in getattr(c, "patches", []):
                    rows.append([title, lab, p.get_x() + p.get_width() / 2, p.get_height()])
        return ["axes", "series", "x", "y"], rows

    def export_csv(self):
        cols, rows = self.plot_rows()
        name = self.chart_var.get() if self.chart_var.get() != CUSTOM else f"{self.y_var.get()}_vs_{self.x_var.get()}"
        path = filedialog.asksaveasfilename(parent=self.frame, defaultextension=".csv",
                                            initialfile="".join(ch if ch.isalnum() else "_" for ch in name) + ".csv",
                                            filetypes=[("CSV", "*.csv")])
        if path:
            with open(path, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(cols)
                w.writerows(rows)

    # ================================================================ selection
    def current(self):
        Qs = self.app.part.QUESTIONS
        self.qi = min(self.qi, len(Qs) - 1)
        q = Qs[self.qi]
        self.si = min(self.si, len(q["subs"]) - 1)
        return q, q["subs"][self.si]

    def _menus(self):
        Qs = self.app.part.QUESTIONS
        qm = tk.Menu(self.q_btn, tearoff=False)
        for i, q in enumerate(Qs):
            qm.add_command(label=f"{qspec.q_label(q):6s}  {q['title']}", command=lambda i=i: self.choose(i, 0))
        self.q_btn["menu"] = qm
        q, _sub = self.current()
        sm = tk.Menu(self.s_btn, tearoff=False)
        for j, s in enumerate(q["subs"]):
            txt = s["text"] if len(s["text"]) <= 80 else s["text"][:79] + "…"
            sm.add_command(label=f"{j + 1}   {txt}", command=lambda j=j: self.choose(self.qi, j))
        self.s_btn["menu"] = sm
        self.q_btn.configure(text=f"Question  {qspec.q_label(q)}   ▾")
        self.s_btn.configure(text=f"Subquestion  {self.si + 1} of {len(q['subs'])}   ▾")

    def choose(self, qi, si):
        self.qi, self.si = qi, si
        self.show_current()

    def go(self):
        """Calculate with the current inputs, then show the chosen subquestion (comments are read again)."""
        self.app.calculate()            # refreshes this page when the calculation succeeds

    def refresh(self):
        if self.part_key != self.app.part.KEY:
            self.part_key = self.app.part.KEY
            self.qi, self.si = 0, 0
        self.show_current()

    def show_current(self):
        self._menus()
        r = self.app.result
        if not r:
            self.calc_lbl.configure(text="not calculated: press Go")
            return
        q, sub = self.current()
        P = r["params"]
        self.calc_lbl.configure(text=f"calculated {r['time']}")
        self._fill_section1(q, sub, P, r)
        self.rel.show(sub, P, r)
        self._setup_plot(sub)
