"""Small shared UI helpers: log rendering, tables, plots (same look as the Village app)."""
import csv
import tkinter as tk
from tkinter import ttk, filedialog

import matplotlib
matplotlib.use("TkAgg")
from matplotlib.figure import Figure  # noqa: E402
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk  # noqa: E402

from .calc import fmt  # noqa: E402

GREEN = "#2e7d32"
RED = "#c62828"
GREY = "#666666"
BLUE = "#1f4e79"
MONO = ("Menlo", 11)

matplotlib.rcParams.update({
    "font.size": 9, "axes.grid": True, "grid.color": "#dddddd", "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 100,
    "axes.prop_cycle": matplotlib.cycler(color=["#1f4e79", "#c55a11", "#548235", "#7f6000",
                                                "#7030a0", "#808080", "#2e75b6", "#bf9000",
                                                "#a5a5a5", "#843c0c"]),
})


def make_text(parent):
    frame = ttk.Frame(parent)
    t = tk.Text(frame, wrap="word", font=MONO, relief="flat", padx=8, pady=6,
                background="white", foreground="#222222")
    sb = ttk.Scrollbar(frame, command=t.yview)
    t.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    t.pack(side="left", fill="both", expand=True)
    t.tag_configure("h", font=("Menlo", 12, "bold"), spacing1=10, spacing3=4)
    t.tag_configure("title", foreground="#111111")
    t.tag_configure("f", foreground=BLUE)
    t.tag_configure("v", font=("Menlo", 11, "bold"))
    t.tag_configure("ok", foreground=GREEN)
    t.tag_configure("fail", foreground=RED)
    t.tag_configure("note", foreground=GREY)
    t.tag_configure("plain", foreground="#222222", lmargin1=16, lmargin2=16, spacing1=2, spacing3=2)
    return frame, t


def _formula(t, formula):
    """Typeset formula (images) with plain-text fallback."""
    from . import mathfmt
    imgs = t.__dict__.setdefault("_imgs", [])
    for kind, txt in mathfmt.pieces(formula):
        if kind == "tex":
            try:
                img = tk.PhotoImage(data=mathfmt.png_b64(txt))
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
    tv.tag_configure("changed", foreground=BLUE, font=("Helvetica", 12, "bold"))
    return frame, tv


def set_columns(tv, columns, widths=None, anchor_first="w"):
    tv["columns"] = [str(c) for c in columns]
    for j, c in enumerate(columns):
        w = (widths[j] if widths and j < len(widths) else None) or max(70, min(320, 8 * len(str(c)) + 20))
        tv.heading(str(c), text=str(c))
        tv.column(str(c), width=w, anchor=anchor_first if j == 0 else "e", stretch=False)


def fill_table(tv, columns, rows, widths=None, tags=None):
    tv.delete(*tv.get_children())
    if not widths:
        widths = []
        for j, c in enumerate(columns):
            w = max(70, 8 * len(str(c)) + 20)
            if rows:
                w = max(w, min(360, 7 * max(len(fmt(r[j])) for r in rows if j < len(r)) + 16))
            widths.append(w)
    set_columns(tv, columns, widths)
    for i, r in enumerate(rows):
        tv.insert("", "end", iid=str(i), values=[fmt(v) for v in r], tags=(tags[i],) if tags and tags[i] else ())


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
    def __init__(self, parent, w=7, h=4.5, toolbar=True):
        super().__init__(parent)
        self.fig = Figure(figsize=(w, h))
        self.canvas = FigureCanvasTkAgg(self.fig, master=self)
        if toolbar:
            tb = NavigationToolbar2Tk(self.canvas, self, pack_toolbar=False)
            tb.update()
            tb.pack(side="bottom", fill="x")
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def draw(self):
        try:
            self.fig.tight_layout()
        except Exception:
            pass
        self.canvas.draw_idle()
