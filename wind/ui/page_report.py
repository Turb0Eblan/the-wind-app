"""Report page: the calculation log of the current part (typeset formulas) and the list of its inputs."""
import tkinter as tk
from tkinter import ttk, filedialog

from ..core.calc import fmt
from .widgets import make_text, render_log
from .export import log_text


class ReportPage:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent, padding=6)
        bar = ttk.Frame(self.frame)
        bar.pack(fill="x")
        ttk.Label(bar, text="Report", font=("Helvetica", 14, "bold")).pack(side="left")
        ttk.Label(bar, text="   section:").pack(side="left")
        self.sec_var = tk.StringVar()
        self.part_key = None
        self.sc = sc = ttk.Combobox(bar, textvariable=self.sec_var, width=40, state="readonly")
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
        if self.part_key != self.app.part.KEY:
            self.sc["values"] = [t for _k, t in self.app.part.REPORT_SECTIONS]
            self.sec_var.set(self.app.part.REPORT_SECTIONS[0][1])
            self.part_key = self.app.part.KEY
        r = self.app.result
        if not r:
            render_log(self.txt, [])
            return
        key = next(k for k, t in self.app.part.REPORT_SECTIONS if t == self.sec_var.get())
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
        t.insert("end", "Tables\n", "h")
        for k, tb in P.tables.items():
            t.insert("end", f"  {tb['title']}: {len(tb['rows'])} rows x {len(tb['columns'])} columns, "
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
