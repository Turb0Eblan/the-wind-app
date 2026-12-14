"""Small shared UI helpers: log rendering, tables, plots (same look as the Village app)."""
import csv
import tkinter as tk
from tkinter import ttk, filedialog

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk  # noqa: E402

from ..core.calc import fmt  # noqa: E402
from . import theme  # noqa: E402

GREEN = theme.OK
RED = theme.ERROR
GREY = theme.MUTED
BLUE = "#1f3864"
MONO = (theme.MONO, 12)

matplotlib.rcParams.update({
    "font.size": 9, "axes.grid": True, "grid.color": "#dddddd", "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 100,
    "axes.prop_cycle": matplotlib.cycler(color=["#1f4e79", "#c55a11", "#548235", "#7f6000",
                                                "#7030a0", "#808080", "#2e75b6", "#bf9000",
                                                "#a5a5a5", "#843c0c"]),
})


def make_text(parent, bg="#ffffff", style="TFrame"):
    frame = ttk.Frame(parent, style=style)
    t = tk.Text(frame, wrap="word", font=MONO, relief="flat", padx=10, pady=8, borderwidth=0,
                background=bg, foreground=theme.TEXT, highlightthickness=0, insertbackground=theme.TEXT,
                selectbackground=theme.SELECT, selectforeground=theme.TEXT)
    sb = ttk.Scrollbar(frame, command=t.yview)
    t.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    t.pack(side="left", fill="both", expand=True)
    t.tag_configure("h", font=theme.F.get("h3", (theme.MONO, 12, "bold")), spacing1=12, spacing3=4)
    t.tag_configure("title", foreground=theme.TEXT, font=theme.F.get("body", MONO))
    t.tag_configure("f", foreground=BLUE)
    t.tag_configure("v", font=("Menlo", 11, "bold"))
    t.tag_configure("ok", foreground=GREEN)
    t.tag_configure("fail", foreground=RED)
    t.tag_configure("note", foreground=GREY)
    t.tag_configure("plain", foreground=theme.TEXT_2, lmargin1=16, lmargin2=16, spacing1=2, spacing3=2)
    return frame, t


def _formula(t, formula, size=13):
    """Typeset formula (images) with plain-text fallback."""
    from ..core import mathfmt
    imgs = t.__dict__.setdefault("_imgs", [])
    for kind, txt in mathfmt.pieces(formula):
        if kind == "tex":
            try:
                img = tk.PhotoImage(data=mathfmt.png_b64(txt, size=size))
                imgs.append(img)
                t.image_create("end", image=img, align="center", padx=2, pady=3)
                continue
            except Exception:
                pass
        t.insert("end", txt, "f")


def render_log(t, steps, clear=True, typeset=True):
    t.configure(state="normal")
    if clear:
        t.delete("1.0", "end")
        t.__dict__["_imgs"] = []
    if not steps:
        t.insert("end", "Nothing calculated yet. Press Calculate.\n", "note")
    for s in steps:
        if s.get("header"):
            t.insert("end", s["title"] + "\n", "h")
            continue
        if s.get("plain"):
            t.insert("end", s["note"] + "\n", "plain")
            continue
        t.insert("end", "  " + s["title"] + "\n", "title")
        if not (s["formula"] or s["value"] is not None or s.get("status")):
            if s.get("note"):
                t.insert("end", "      " + s["note"] + "\n", "note")
            continue
        t.insert("end", "      ")
        if s["formula"]:
            if typeset:
                _formula(t, s["formula"])
            else:
                t.insert("end", s["formula"], "f")
        if s["value"] is not None:
            t.insert("end", "   =  " if s["formula"] else "", "f")
            t.insert("end", fmt(s["value"]) + (" " + s["unit"] if s["unit"] else ""), "v")
        st = s.get("status", "")
        if st:
            tag = "ok" if st in ("OK", "chosen") else ("fail" if st in ("FAIL", "check") else "note")
            t.insert("end", f"   [{st}]", tag)
        t.insert("end", "\n")
        if s.get("note"):
            t.insert("end", "      " + s["note"] + "\n", "note")
    t.configure(state="disabled")


def make_table(parent, height=10):
    frame = ttk.Frame(parent)
    tv = ttk.Treeview(frame, show="headings", height=height)
    sy = ttk.Scrollbar(frame, orient="vertical", command=tv.yview)
    sx = ttk.Scrollbar(frame, orient="horizontal", command=tv.xview)
    tv.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
    tv.grid(row=0, column=0, sticky="nsew")
    sy.grid(row=0, column=1, sticky="ns")
    sx.grid(row=1, column=0, sticky="ew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    tv.tag_configure("chosen", background="#cfe8c6", foreground="#12320f")
    tv.tag_configure("best", background="#cfe8c6", foreground="#12320f")
    tv.tag_configure("stall", background="#fbe7b5", foreground="#4a3500")
    tv.tag_configure("changed", foreground=theme.INFO, font=theme.F.get("body_b"))
    return frame, tv


def set_columns(tv, columns, widths=None, anchor_first="w"):
    tv["columns"] = [str(c) for c in columns]
    for j, c in enumerate(columns):
        w = (widths[j] if widths and j < len(widths) else None) or max(70, min(340, 9 * len(str(c)) + 22))
        tv.heading(str(c), text=str(c))
        tv.column(str(c), width=w, anchor=anchor_first if j == 0 else "e", stretch=False)


def fill_table(tv, columns, rows, widths=None, tags=None, marks=None):
    """marks: {"rows": {i: "best" | "stall"}, "cells": {(i, j)}} -> coloured rows and a star on best cells."""
    tv.delete(*tv.get_children())
    if not widths:
        star_cols = {j for _i, j in (marks or {}).get("cells", set())}
        widths = []
        for j, c in enumerate(columns):
            w = max(70, 9 * len(str(c)) + 22)
            if rows:
                w = max(w, min(380, 9 * max(len(fmt(r[j])) for r in rows if j < len(r)) + 20
                               + (22 if j in star_cols else 0)))
            widths.append(w)
    set_columns(tv, columns, widths)
    marks = marks or {}
    cells = marks.get("cells", set())
    rtags = marks.get("rows", {})
    for i, r in enumerate(rows):
        vals = [("\u2605 " if (i, j) in cells else "") + fmt(v) for j, v in enumerate(r)]
        tag = rtags.get(i) or (tags[i] if tags and tags[i] else "")
        tv.insert("", "end", iid=str(i), values=vals, tags=(tag,) if tag else ())


def write_csv(path, columns, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(columns)
        w.writerows(rows)


def export_csv(columns, rows, parent=None, name="table"):
    path = filedialog.asksaveasfilename(parent=parent, defaultextension=".csv",
                                        initialfile="".join(ch if ch.isalnum() else "_" for ch in name) + ".csv",
                                        filetypes=[("CSV", "*.csv")])
    if path:
        write_csv(path, columns, rows)
    return path


class Plot(ttk.Frame):
    def __init__(self, parent, w=7, h=4.5, toolbar=True, style="TFrame"):
        super().__init__(parent, style=style)
        self.fig = Figure(figsize=(w, h))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        if toolbar:
            tb = NavigationToolbar2Tk(self.canvas, self, pack_toolbar=False)
            tb.update()
            tb.pack(side="bottom", fill="x")
        self.canvas.get_tk_widget().configure(highlightthickness=0, background=theme.GROUND)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def draw(self):
        try:
            self.fig.tight_layout()
        except Exception:
            pass
        self.canvas.draw_idle()


# ------------------------------------------------------------ editing helpers
def conv(s, ref):
    """Text typed by the user -> value of the same type as ref (1/3 accepted)."""
    s = s.strip()
    if isinstance(ref, bool):
        return s.lower() in ("1", "true", "yes")
    if isinstance(ref, (int, float)):
        try:
            v = float(s.replace(",", "."))
        except ValueError:
            if "/" in s:
                try:
                    n, d = s.split("/")
                    v = float(n) / float(d)
                except (ValueError, ZeroDivisionError):
                    return ref
            else:
                return ref
        return int(v) if isinstance(ref, int) and v == int(v) else v
    if isinstance(ref, str):
        return s
    return s


def inline_edit(tv, row, col_index, on_done):
    """Entry placed over a Treeview cell; Enter or leaving the cell confirms, Esc cancels."""
    bbox = tv.bbox(row, f"#{col_index + 1}")
    if not bbox:
        return
    x, y, w, h = bbox
    old = tv.item(row, "values")[col_index]
    e = ttk.Entry(tv)
    e.insert(0, old)
    e.select_range(0, "end")
    e.place(x=x, y=y, width=max(w, 90), height=h)
    e.focus_set()
    state = {"done": False}

    def done(_e=None):
        if state["done"]:
            return
        state["done"] = True
        val = e.get()
        e.destroy()
        if val != old:
            on_done(val)

    def cancel(_e=None):
        state["done"] = True
        e.destroy()
    e.bind("<Return>", done)
    e.bind("<KP_Enter>", done)
    e.bind("<FocusOut>", done)
    e.bind("<Escape>", cancel)


def legend(parent, items, star_text):
    """Colour legend: items = [(text, tag)] with tag 'best' or 'stall'."""
    colours = {"best": ("#cfe8c6", "#12320f"), "stall": ("#fbe7b5", "#4a3500")}
    f = ttk.Frame(parent)
    for txt, tag in items:
        bg, fg = colours[tag]
        tk.Label(f, text=f"  {txt}  ", background=bg, foreground=fg, font=theme.F.get("small"),
                 padx=4, pady=2).pack(side="left", padx=(0, 6))
    if star_text:
        ttk.Label(f, text="★ " + star_text, style="Muted.TLabel").pack(side="left")
    return f
