"""Main window: pages on top (Inputs, Airfoil data, Tables, Charts, Report),
Calculate and status at the bottom - same layout as the Village app."""
import json
import os
import traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from .params import Params, read_polar
from .engine import run as run_engine
from .calc import fmt
from .charts import CHARTS
from .ui_common import (make_text, render_log, make_table, fill_table, set_columns, export_csv, write_csv, Plot,
                        GREEN, RED, GREY)

STATE_FILE = os.path.join(os.path.expanduser("~"), ".wind_blade_state.json")


def _conv(s, ref):
    s = s.strip()
    if isinstance(ref, bool):
        return s.lower() in ("1", "true", "yes")
    if isinstance(ref, (int, float)):
        try:
            v = float(s.replace(",", "."))
        except ValueError:
            if "/" in s:                      # allow 1/3
                try:
                    n, d = s.split("/")
                    v = float(n) / float(d)
                except (ValueError, ZeroDivisionError):
                    return ref
            else:
                return ref
        return int(v) if isinstance(ref, int) and v == int(v) else v
    return s


def _inline_edit(tv, row, col_index, on_done):
    """Entry placed over a Treeview cell."""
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


class App:
    PAGES = ("Inputs", "Airfoil data", "Tables", "Charts", "Report")

    def __init__(self, root):
        self.root = root
        root.title("Wind turbine blade design - NACA 0018 rotor (BE Wind Energy part 1)")
        root.geometry("1320x840")
        root.minsize(1000, 640)
        self.params = Params()
        self.settings = dict(auto_calc=True, remember=True)
        self.result = None
        self.page = None
        self._load_state()

        style = ttk.Style()
        style.configure("Treeview", rowheight=20)

        top = ttk.Frame(root, padding=(6, 6, 6, 2))
        top.pack(side="top", fill="x")
        for name in self.PAGES:
            ttk.Button(top, text=name, command=lambda n=name: self.show(n)).pack(side="left", padx=(0, 4))
        ttk.Separator(top, orient="vertical").pack(side="left", fill="y", padx=10)
        self.summary = ttk.Label(top, text="", foreground=GREY)
        self.summary.pack(side="left")

        bot = ttk.Frame(root, padding=(6, 2, 6, 6))
        bot.pack(side="bottom", fill="x")
        self.auto_var = tk.BooleanVar(value=self.settings["auto_calc"])
        ttk.Checkbutton(bot, text="Calculate after every change", variable=self.auto_var,
                        command=self._store_settings).pack(side="left")
        self.rem_var = tk.BooleanVar(value=self.settings["remember"])
        ttk.Checkbutton(bot, text="Keep inputs between sessions", variable=self.rem_var,
                        command=self._store_settings).pack(side="left", padx=10)
        self.calc_btn = ttk.Button(bot, text="Calculate", command=self.calculate)
        self.calc_btn.pack(side="right")
        self.status = ttk.Label(bot, text="", foreground=GREY)
        self.status.pack(side="right", padx=10)

        ttk.Separator(root).pack(side="top", fill="x")
        ttk.Separator(root).pack(side="bottom", fill="x")
        body = ttk.Frame(root)
        body.pack(fill="both", expand=True)
        self.pages = {
            "Inputs": InputsPage(body, self),
            "Airfoil data": AirfoilPage(body, self),
            "Tables": TablesPage(body, self),
            "Charts": ChartsPage(body, self),
            "Report": ReportPage(body, self),
        }
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.calculate()
        self.show("Inputs")

    def show(self, name):
        for p in self.pages.values():
            p.frame.pack_forget()
        self.pages[name].frame.pack(fill="both", expand=True)
        self.page = name
        self.pages[name].refresh()

    # ------------------------------------------------------------ calculation
    def changed(self):
        """Called by the pages after an input was edited."""
        n = len(self.params.diff_from_default())
        if self.auto_var.get():
            self.calculate()
        else:
            self.status.configure(text=f"inputs changed ({n} from defaults) - press Calculate", foreground=RED)

    def calculate(self):
        try:
            r = run_engine(self.params.snapshot())
        except Exception as e:
            self.status.configure(text=f"Calculation error: {e}", foreground=RED)
            traceback.print_exc()
            return
        self.result = r
        nf = len(r["fails"])
        nd = len(self.params.diff_from_default())
        self.status.configure(
            text=f"calculated {r['time']}  ({r['seconds'] * 1000:.0f} ms), {r['n_checks']} checks, "
                 + (f"{nf} to check" if nf else "all OK")
                 + (f", {nd} input(s) changed from the task" if nd else ", task inputs"),
            foreground=RED if nf else GREEN)
        best, st = r["best"], r["stall"]
        q = r["q12"]["base"]
        self.summary.configure(
            text=f"alpha_opt = {fmt(best[0])} deg (CL/CD = {fmt(best[3])}), alpha_stall = {fmt(st[0])} deg,  "
                 f"design alpha = {fmt(r['alpha'])} deg  |  lambda_R = {fmt(q['lamR'])}: CP = {q['CP']:.4f}, "
                 f"CT = {q['CT']:.4f}, S_B/S_D = {q['SB'] * 100:.2f} %")
        if self.page:
            self.pages[self.page].refresh()

    # ------------------------------------------------------------ state
    def _store_settings(self):
        self.settings["auto_calc"] = self.auto_var.get()
        self.settings["remember"] = self.rem_var.get()

    def _load_state(self):
        try:
            with open(STATE_FILE, encoding="utf-8") as f:
                d = json.load(f)
            self.settings.update(d.get("settings", {}))
            if self.settings.get("remember") and d.get("params"):
                self.params.load_json(d["params"])
        except Exception:
            pass

    def on_close(self):
        try:
            self._store_settings()
            d = dict(settings=self.settings)
            if self.settings.get("remember"):
                d["params"] = self.params.to_json()
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(d, f)
        except Exception:
            pass
        self.root.destroy()


# ===================================================================== Inputs
class InputsPage:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent, padding=6)
        bar = ttk.Frame(self.frame)
        bar.pack(fill="x")
        ttk.Label(bar, text="Inputs", font=("Helvetica", 14, "bold")).pack(side="left")
        ttk.Label(bar, text="  double-click a value to edit (Enter to confirm, Esc to cancel); changed values are blue",
                  foreground=GREY).pack(side="left")
        ttk.Button(bar, text="Reset all to task values", command=self.reset).pack(side="right")
        ttk.Button(bar, text="Load...", command=self.load).pack(side="right", padx=4)
        ttk.Button(bar, text="Save...", command=self.save).pack(side="right")
        self.changed_lbl = ttk.Label(bar, text="", foreground=RED)
        self.changed_lbl.pack(side="right", padx=10)

        pw = ttk.PanedWindow(self.frame, orient="horizontal")
        pw.pack(fill="both", expand=True, pady=4)
        self.sec = tk.Listbox(pw, width=36, activestyle="none", exportselection=False, relief="flat")
        pw.add(self.sec, weight=0)
        self.items = [("sec", n, t) for n, t, _ in app.params.sections]
        self.items.append(("tab", "TSR", "Reference: typical TSR of rotor types"))
        self.items.append(("all", "", "All inputs (one list)"))
        for _k, _n, title in self.items:
            self.sec.insert("end", title)
        self.sec.bind("<<ListboxSelect>>", lambda e: self.show_sel())
        right = ttk.Frame(pw)
        pw.add(right, weight=1)
        self.src = ttk.Label(right, text="", foreground=GREY)
        self.src.pack(anchor="w")
        tf, self.tv = make_table(right, height=24)
        tf.pack(fill="both", expand=True)
        self.tv.bind("<Double-1>", self.edit)
        rb = ttk.Frame(right)
        rb.pack(fill="x", pady=4)
        self.add_btn = ttk.Button(rb, text="Add row", command=self.add_row)
        self.del_btn = ttk.Button(rb, text="Delete row", command=self.del_row)
        self.hint = ttk.Label(rb, text="", foreground=GREY)
        self.hint.pack(side="right")
        self.sec.selection_set(0)
        self.cur = self.items[0]

    def refresh(self):
        self.show_sel()

    def show_sel(self):
        sel = self.sec.curselection()
        if sel:
            self.cur = self.items[sel[0]]
        kind, name, _ = self.cur
        P = self.app.params
        base = Params()
        self.tv.delete(*self.tv.get_children())
        self.add_btn.pack_forget()
        self.del_btn.pack_forget()
        if kind in ("sec", "all"):
            set_columns(self.tv, ["parameter", "value", "unit", "source"], [400, 140, 70, 430])
            for (n, title, items), (_n, _t, bitems) in zip(P.sections, base.sections):
                if kind == "sec" and n != name:
                    continue
                for it, b in zip(items, bitems):
                    tag = ("changed",) if it["value"] != b["value"] else ()
                    v = it["value"]
                    shown = fmt(v, 6) if isinstance(v, float) else str(v)
                    self.tv.insert("", "end", iid=f"{n}.{it['key']}", values=[it["label"], shown, it["unit"],
                                                                              it["source"]], tags=tag)
            self.src.configure(text="Scalar inputs. Fractions such as 1/3 are accepted. "
                                    "Angle modes: 'best', 'stall' or a number in degrees.")
            self.hint.configure(text="")
        else:
            t = P.tables[name]
            set_columns(self.tv, t["columns"], [220] + [110] * (len(t["columns"]) - 1))
            bt = base.tables[name]["rows"]
            for j, row in enumerate(t["rows"]):
                tag = ("changed",) if j >= len(bt) or row != bt[j] else ()
                self.tv.insert("", "end", iid=str(j), values=[fmt(v) if not isinstance(v, str) else v for v in row],
                               tags=tag)
            self.src.configure(text=t["title"] + "   |   source: " + t["source"])
            self.add_btn.pack(side="left")
            self.del_btn.pack(side="left", padx=4)
            self.hint.configure(text="used for the comments of Q8 and Q9 (which rotor types fit the found lambda_R)")
        n = len(P.diff_from_default())
        self.changed_lbl.configure(text=f"{n} input(s) changed from the task" if n else "")

    def edit(self, ev):
        row = self.tv.identify_row(ev.y)
        if not row:
            return
        kind, name, _ = self.cur
        P = self.app.params
        if kind in ("sec", "all"):
            def done(val):
                P.set(row, _conv(val, P[row]))
                self.show_sel()
                self.app.changed()
            _inline_edit(self.tv, row, 1, done)
        else:
            ci = int(self.tv.identify_column(ev.x)[1:]) - 1
            r = P.tables[name]["rows"][int(row)]

            def done(val):
                r[ci] = _conv(val, r[ci]) if not isinstance(r[ci], str) else val
                self.show_sel()
                self.app.changed()
            _inline_edit(self.tv, row, ci, done)

    def add_row(self):
        kind, name, _ = self.cur
        t = self.app.params.tables[name]
        t["rows"].append(list(t["rows"][-1]) if t["rows"] else [0] * len(t["columns"]))
        self.show_sel()

    def del_row(self):
        kind, name, _ = self.cur
        sel = self.tv.selection()
        if sel:
            del self.app.params.tables[name]["rows"][int(sel[0])]
            self.show_sel()
            self.app.changed()

    def reset(self):
        if messagebox.askyesno("Reset", "Reset every input and both airfoil tables to the task values?",
                               parent=self.frame):
            self.app.params = Params()
            self.show_sel()
            self.app.changed()

    def save(self):
        path = filedialog.asksaveasfilename(parent=self.frame, defaultextension=".json",
                                            initialfile="wind_blade_inputs.json", filetypes=[("JSON", "*.json")])
        if path:
            self.app.params.save(path)

    def load(self):
        path = filedialog.askopenfilename(parent=self.frame, filetypes=[("JSON", "*.json")])
        if path:
            p = Params()
            p.load(path)
            self.app.params = p
            self.show_sel()
            self.app.changed()


# ===================================================================== Airfoil
class AirfoilPage:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent, padding=6)
        bar = ttk.Frame(self.frame)
        bar.pack(fill="x")
        ttk.Label(bar, text="Airfoil data NACA 0018", font=("Helvetica", 14, "bold")).pack(side="left")
        ttk.Label(bar, text="  double-click a cell to edit; the column marked * is the Reynolds number used",
                  foreground=GREY).pack(side="left")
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
        self.src = ttk.Label(rb, text="", foreground=GREY)
        self.src.pack(side="left", padx=10)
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
        base = Params()
        re = str(P["design.re"]).strip()
        for k, tv in self.tvs.items():
            t = P.tables[k]
            cols = [("* " + c if c == re else c) for c in t["columns"]]
            tv.delete(*tv.get_children())
            set_columns(tv, cols, [60] + [72] * (len(cols) - 1))
            bt = base.tables[k]["rows"]
            for j, row in enumerate(t["rows"]):
                tag = ("changed",) if j >= len(bt) or row != bt[j] else ()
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
            r[ci] = _conv(val, float(r[ci]))
            self.refresh()
            self.app.changed()
        _inline_edit(tv, row, ci, done)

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
        base = Params()
        for k in ("CL", "CD"):
            self.app.params.tables[k] = base.tables[k]
        self.refresh()
        self.app.changed()


# ===================================================================== Tables
class TablesPage:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent, padding=6)
        bar = ttk.Frame(self.frame)
        bar.pack(fill="x")
        ttk.Label(bar, text="Result tables", font=("Helvetica", 14, "bold")).pack(side="left", padx=(0, 10))
        self.var = tk.StringVar()
        self.cb = ttk.Combobox(bar, textvariable=self.var, width=48, state="readonly")
        self.cb.pack(side="left")
        self.cb.bind("<<ComboboxSelected>>", lambda e: self.show_table())
        ttk.Button(bar, text="Previous", command=lambda: self.step(-1)).pack(side="left", padx=(8, 2))
        ttk.Button(bar, text="Next", command=lambda: self.step(1)).pack(side="left")
        ttk.Button(bar, text="Export everything...", command=self.export_all).pack(side="right")
        ttk.Button(bar, text="Export CSV", command=self.export_one).pack(side="right", padx=4)
        tf, self.tv = make_table(self.frame, height=24)
        tf.pack(fill="both", expand=True, pady=4)
        self.note = ttk.Label(self.frame, text="", foreground=GREY)
        self.note.pack(anchor="w")

    def refresh(self):
        r = self.app.result
        if not r:
            return
        names = list(r["tables"])
        self.cb["values"] = names
        if self.var.get() not in names:
            self.var.set(next((n for n in names if n.startswith("Q6")), names[0]))
        self.show_table()

    def step(self, k):
        names = list(self.cb["values"])
        if names:
            i = (names.index(self.var.get()) + k) % len(names)
            self.var.set(names[i])
            self.show_table()

    def show_table(self):
        r = self.app.result
        if not r or self.var.get() not in r["tables"]:
            return
        cols, rows = r["tables"][self.var.get()]
        tags = None
        if self.var.get().startswith("Q4"):
            tags = ["", "chosen"]
        fill_table(self.tv, cols, rows, tags=tags)
        name = self.var.get()
        if name.startswith("Q6") or "Blade table" in name:
            self.note.configure(text="angles in degrees; c (m) = c/R x R;  W2/v1^2 = (1 - a)^2 + lambda_i^2;  "
                                     "CM term = W2 c/R r/R (CL sin beta - CD cos beta);  "
                                     "CT term = W2 c/R (CL cos beta + CD sin beta)")
        else:
            self.note.configure(text="")

    def export_one(self):
        r = self.app.result
        if r and self.var.get() in r["tables"]:
            cols, rows = r["tables"][self.var.get()]
            export_csv(cols, rows, self.frame, self.var.get())

    def export_all(self):
        r = self.app.result
        if not r:
            return
        d = filedialog.askdirectory(parent=self.frame, title="Folder for tables, charts and log")
        if not d:
            return
        export_everything(r, d)
        messagebox.showinfo("Export", f"{len(r['tables'])} tables (CSV), {len(CHARTS)} charts (PNG), "
                            f"the calculation log and the inputs were written to\n{d}", parent=self.frame)


def _safe(name):
    return "".join(ch if ch.isalnum() or ch in "-." else "_" for ch in name).strip("_")


def export_everything(r, d):
    from matplotlib.figure import Figure
    for name, (cols, rows) in r["tables"].items():
        write_csv(os.path.join(d, _safe(name) + ".csv"), cols, rows)
    for k, (name, fn) in enumerate(CHARTS):
        fig = Figure(figsize=(11, 6))
        fn(fig, r)
        try:
            fig.tight_layout()
        except Exception:
            pass
        fig.savefig(os.path.join(d, f"chart_{k + 1:02d}_{_safe(name)}.png"), dpi=150)
    with open(os.path.join(d, "calculation_log.txt"), "w", encoding="utf-8") as f:
        f.write(log_text(r))
    r["params"].save(os.path.join(d, "inputs.json"))


def log_text(r):
    out = []
    for s in r["log"].steps:
        if s.get("header"):
            out.append(f"\n== {s['title']}")
        elif s.get("plain"):
            out.append("  " + s["note"])
        else:
            line = f"  {s['title']}"
            if s["formula"] or s["value"] is not None:
                line += f": {s['formula']}"
                if s["value"] is not None:
                    line += f" = {fmt(s['value'])} {s['unit']}"
            if s["status"]:
                line += f" [{s['status']}]"
            out.append(line)
            if s["note"]:
                out.append("      " + s["note"])
    return "\n".join(out) + "\n"


# ===================================================================== Charts
class ChartsPage:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent, padding=6)
        pw = ttk.PanedWindow(self.frame, orient="horizontal")
        pw.pack(fill="both", expand=True)
        left = ttk.Frame(pw)
        pw.add(left, weight=0)
        ttk.Label(left, text="Charts", font=("Helvetica", 14, "bold")).pack(anchor="w")
        self.lb = tk.Listbox(left, width=36, activestyle="none", exportselection=False, relief="flat")
        self.lb.pack(fill="both", expand=True, pady=4)
        for name, _f in CHARTS:
            self.lb.insert("end", name)
        self.lb.selection_set(0)
        self.lb.bind("<<ListboxSelect>>", lambda e: self.refresh())
        ttk.Label(left, text="Toolbar under the chart: zoom, pan, save as PNG / PDF / SVG.",
                  foreground=GREY, wraplength=250).pack(anchor="w")
        self.pl = Plot(pw, 9, 6)
        pw.add(self.pl, weight=1)

    def refresh(self):
        r = self.app.result
        self.pl.fig.clear()
        if r:
            sel = self.lb.curselection()
            name, fn = CHARTS[sel[0] if sel else 0]
            try:
                fn(self.pl.fig, r)
            except Exception as e:
                self.pl.fig.text(0.5, 0.5, f"Chart error: {e}", ha="center", color=RED)
        self.pl.draw()


# ===================================================================== Report
class ReportPage:
    SECTIONS = [("all", "All sections"), ("I.1", "I.1 Airfoil, best L/D (Q1-Q4)"),
                ("I.2", "I.2 Blade elements, chord, twist (Q5-Q7)"), ("I.2b", "Q8-Q9 TSR from a measured chord"),
                ("I.2c", "Q10 Blade surface S_B/S_D"), ("I.3", "I.3 CT, CM, CP (Q11)"),
                ("Q12", "Q12 Case study"), ("PW", "Power curve (V90 size)")]

    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent, padding=6)
        bar = ttk.Frame(self.frame)
        bar.pack(fill="x")
        ttk.Label(bar, text="Report", font=("Helvetica", 14, "bold")).pack(side="left")
        ttk.Label(bar, text="   section:").pack(side="left")
        self.sec_var = tk.StringVar(value=self.SECTIONS[0][1])
        sc = ttk.Combobox(bar, textvariable=self.sec_var, values=[t for _k, t in self.SECTIONS], width=40,
                          state="readonly")
        sc.pack(side="left", padx=4)
        sc.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        self.typeset = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Typeset formulas", variable=self.typeset, command=self.refresh).pack(side="left",
                                                                                                         padx=8)
        ttk.Button(bar, text="Save log as text...", command=self.save_txt).pack(side="right")
        nb = ttk.Notebook(self.frame)
        nb.pack(fill="both", expand=True, pady=4)
        f1 = ttk.Frame(nb)
        nb.add(f1, text="Calculation log")
        tfr, self.txt = make_text(f1)
        tfr.pack(fill="both", expand=True)
        f2 = ttk.Frame(nb)
        nb.add(f2, text="Inputs of this calculation")
        tfr2, self.txt2 = make_text(f2)
        tfr2.pack(fill="both", expand=True)

    def refresh(self):
        r = self.app.result
        if not r:
            render_log(self.txt, [])
            return
        key = next(k for k, t in self.SECTIONS if t == self.sec_var.get())
        steps = r["log"].steps if key == "all" else r["log"].for_tags(key)
        render_log(self.txt, steps, typeset=self.typeset.get())
        t = self.txt2
        t.configure(state="normal")
        t.delete("1.0", "end")
        P = r["params"]
        t.insert("end", f"Calculated at {r['time']}\n", "h")
        diff = P.diff_from_default()
        t.insert("end", "Changed from the task values\n", "h")
        if not diff:
            t.insert("end", "  none - all inputs are the task values\n", "note")
        for k, a, b in diff:
            lab = P.label(k)[0] if not k.startswith("table.") else k
            t.insert("end", f"  {lab:60s} {a} -> {b}\n", "fail")
        for n, title, items in P.sections:
            t.insert("end", title + "\n", "h")
            for it in items:
                v = it["value"]
                t.insert("end", f"  {it['label']:60s} {fmt(v, 6) if isinstance(v, float) else v} {it['unit']}\n")
        t.insert("end", "Airfoil tables\n", "h")
        for k in ("CL", "CD"):
            tb = P.tables[k]
            t.insert("end", f"  {k}: {len(tb['rows'])} angles x {len(tb['columns']) - 1} Reynolds numbers, "
                            f"source {tb['source']}\n")
        t.configure(state="disabled")

    def save_txt(self):
        r = self.app.result
        if not r:
            return
        path = filedialog.asksaveasfilename(parent=self.frame, defaultextension=".txt",
                                            initialfile="calculation_log.txt", filetypes=[("Text", "*.txt")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(log_text(r))


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()
