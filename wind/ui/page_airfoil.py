"""Part 1 page: airfoil polars CL / CD (alpha x Re), editable, with a live plot."""
import os
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..core.calc import fmt
from ..part1.params import read_polar
from .widgets import make_table, set_columns, Plot, conv, inline_edit, legend, RED, GREY


class Page:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent, padding=(24, 14, 24, 10))
        bar = ttk.Frame(self.frame)
        bar.pack(fill="x")
        ttk.Label(bar, text="Airfoil data NACA 0018", style="H1.TLabel").pack(side="left")
        ttk.Label(bar, text="  double-click a cell to edit; the column marked * is the Reynolds number used",
                  style="Muted.TLabel").pack(side="left")
        ttk.Button(bar, text="Reset tables to course files", command=self.reset).pack(side="right")
        ttk.Button(bar, text="Import .txt...", command=self.import_file).pack(side="right", padx=4)
        self.re_var = tk.StringVar()
        self.re_cb = ttk.Combobox(bar, textvariable=self.re_var, width=8, state="readonly")
        self.re_cb.bind("<<ComboboxSelected>>", lambda e: self.set_re())
        self.re_cb.pack(side="right", padx=4)
        ttk.Label(bar, text="Re used:").pack(side="right")
        self.changed_lbl = ttk.Label(bar, text="", foreground=RED)
        self.changed_lbl.pack(side="right", padx=10)

        pw = ttk.PanedWindow(self.frame, orient="horizontal")
        pw.pack(fill="both", expand=True, pady=4)
        left = ttk.Frame(pw)
        pw.add(left, weight=3)
        self.nb = ttk.Notebook(left)
        self.nb.pack(fill="both", expand=True)
        self.tvs = {}
        for k in ("CL", "CD"):
            f = ttk.Frame(self.nb)
            self.nb.add(f, text=f"  {k}  ")
            tf, tv = make_table(f, height=26)
            tf.pack(fill="both", expand=True)
            tv.bind("<Double-1>", lambda e, kk=k: self.edit(e, kk))
            self.tvs[k] = tv
        rb = ttk.Frame(left)
        rb.pack(fill="x", pady=4)
        ttk.Button(rb, text="Add row (angle)", command=self.add_row).pack(side="left")
        ttk.Button(rb, text="Delete row", command=self.del_row).pack(side="left", padx=4)
        self.src = ttk.Label(rb, text="", style="Muted.TLabel")
        self.src.pack(side="left", padx=10)
        legend(left, *app.parts["part1"].LEGEND).pack(anchor="w")
        right = ttk.Frame(pw)
        pw.add(right, weight=2)
        self.rng = tk.StringVar(value="0 - 25 deg")
        rr = ttk.Frame(right)
        rr.pack(fill="x")
        for v in ("0 - 25 deg", "0 - 180 deg"):
            ttk.Radiobutton(rr, text=v, value=v, variable=self.rng, command=self.plot).pack(side="left", padx=4)
        self.pl = Plot(right, 5, 6)
        self.pl.pack(fill="both", expand=True)

    def cur(self):
        return "CL" if self.nb.index("current") == 0 else "CD"

    def refresh(self):
        P = self.app.params
        base = type(P)()
        re = str(P["design.re"]).strip()
        for k, tv in self.tvs.items():
            t = P.tables[k]
            cols = [("* " + c if c == re else c) for c in t["columns"]]
            tv.delete(*tv.get_children())
            set_columns(tv, cols, [60] + [72] * (len(cols) - 1))
            bt = base.tables[k]["rows"]
            r = self.app.result
            for j, row in enumerate(t["rows"]):
                tag = ("changed",) if j >= len(bt) or row != bt[j] else ()
                if r and not tag:
                    if abs(float(row[0]) - r["best"][0]) < 1e-9:
                        tag = ("best",)
                    elif abs(float(row[0]) - r["stall"][0]) < 1e-9:
                        tag = ("stall",)
                tv.insert("", "end", iid=str(j), values=[fmt(v, 5) for v in row], tags=tag)
        self.re_cb["values"] = P.tables["CL"]["columns"][1:]
        self.re_var.set(re)
        self.src.configure(text="source: " + P.tables["CL"]["source"] + ", " + P.tables["CD"]["source"])
        n = sum(1 for k, _a, _b in P.diff_from_default() if k.startswith("table.C"))
        self.changed_lbl.configure(text="tables edited" if n else "")
        self.plot()

    def plot(self):
        r = self.app.result
        fig = self.pl.fig
        fig.clear()
        if r:
            af = r["airfoil"]
            amax = 25 if self.rng.get().startswith("0 - 25") else 180
            m = af["alpha"] <= amax
            ax = fig.add_subplot(2, 1, 1)
            ax.plot(af["alpha"][m], af["CL"][m], "o-", ms=2.5, label="CL")
            ax.plot(af["alpha"][m], af["CD"][m], "s-", ms=2.5, label="CD")
            ax.set_ylabel("CL, CD")
            ax.set_title(f"Re = {r['params']['design.re']}")
            ax.legend()
            ax2 = fig.add_subplot(2, 1, 2)
            ax2.plot(af["alpha"][m], af["LDR"][m], "o-", ms=2.5, color="#548235")
            ax2.set_ylabel("CL/CD")
            ax2.set_xlabel("alpha (deg)")
            for (a, cl, _cd, q), col, nm in ((r["best"], "#1f4e79", "best L/D"), (r["stall"], "#c62828", "stall")):
                for x in (ax, ax2):
                    x.axvline(a, color=col, lw=0.8, ls="--")
                ax2.annotate(f"{nm} {fmt(a)} deg", (a, q), xytext=(4, 4), textcoords="offset points", color=col)
        self.pl.draw()

    def set_re(self):
        self.app.params.set("design.re", self.re_var.get())
        self.app.changed()
        self.refresh()

    def edit(self, ev, k):
        tv = self.tvs[k]
        row = tv.identify_row(ev.y)
        if not row:
            return
        ci = int(tv.identify_column(ev.x)[1:]) - 1
        r = self.app.params.tables[k]["rows"][int(row)]
        if ci >= len(r):
            return

        def done(val):
            r[ci] = conv(val, float(r[ci]))
            self.refresh()
            self.app.changed()
        inline_edit(tv, row, ci, done)

    def add_row(self):
        k = self.cur()
        t = self.app.params.tables[k]
        sel = self.tvs[k].selection()
        j = int(sel[0]) if sel else len(t["rows"]) - 1
        t["rows"].insert(j + 1, list(t["rows"][j]))
        self.refresh()

    def del_row(self):
        k = self.cur()
        sel = self.tvs[k].selection()
        if sel:
            del self.app.params.tables[k]["rows"][int(sel[0])]
            self.refresh()
            self.app.changed()

    def import_file(self):
        k = self.cur()
        path = filedialog.askopenfilename(parent=self.frame, title=f"Polar file for {k}",
                                          filetypes=[("Text", "*.txt *.dat *.tsv"), ("All", "*")])
        if not path:
            return
        try:
            cols, rows = read_polar(path)
        except Exception as e:
            messagebox.showerror("Import", f"Could not read the file:\n{e}", parent=self.frame)
            return
        t = self.app.params.tables[k]
        t["columns"], t["rows"], t["source"] = cols, rows, os.path.basename(path)
        self.refresh()
        self.app.changed()

    def reset(self):
        base = type(P)()
        for k in ("CL", "CD"):
            self.app.params.tables[k] = base.tables[k]
        self.refresh()
        self.app.changed()
