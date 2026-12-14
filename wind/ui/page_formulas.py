"""Formulas page: every formula used in the current part, typeset, with its meaning and source,
and the list of symbols. The formulas themselves are declared in wind/partN/formulas.py."""
import tkinter as tk
from tkinter import ttk, filedialog

from .widgets import make_text, render_log


def _steps(sections):
    steps = []
    for title, items in sections:
        steps.append(dict(header=True, title=title, tag=""))
        for name, formula, meaning, source in items:
            note = "   |   ".join(x for x in (meaning, ("source: " + source) if source else "") if x)
            steps.append(dict(tag="", title=name, formula=formula, value=None, unit="", status="", note=note))
    return steps


class FormulasPage:
    def __init__(self, parent, app):
        self.app = app
        self.part_key = None
        self.frame = ttk.Frame(parent, padding=(24, 14, 24, 10))
        bar = ttk.Frame(self.frame)
        bar.pack(fill="x")
        ttk.Label(bar, text="Formulas", style="H1.TLabel").pack(side="left")
        ttk.Label(bar, text="   section:").pack(side="left")
        self.sec_var = tk.StringVar()
        self.sc = ttk.Combobox(bar, textvariable=self.sec_var, width=40, state="readonly")
        self.sc.pack(side="left", padx=4)
        self.sc.bind("<<ComboboxSelected>>", lambda e: self.show())
        self.typeset = tk.BooleanVar(value=True)
        ttk.Checkbutton(bar, text="Typeset formulas", variable=self.typeset, command=self.show).pack(side="left",
                                                                                                      padx=8)
        ttk.Button(bar, text="Save as text...", command=self.save_txt).pack(side="right")
        tfr, self.txt = make_text(self.frame)
        tfr.pack(fill="both", expand=True, pady=4)

    def refresh(self):
        if self.part_key != self.app.part.KEY:
            names = ["All formulas"] + [t for t, _i in self.app.part.FORMULAS] + ["Symbols"]
            self.sc["values"] = names
            self.sec_var.set(names[0])
            self.part_key = self.app.part.KEY
        self.show()

    def show(self):
        part = self.app.part
        sel = self.sec_var.get()
        if sel == "Symbols":
            secs = []
        elif sel == "All formulas":
            secs = part.FORMULAS
        else:
            secs = [s for s in part.FORMULAS if s[0] == sel]
        steps = _steps(secs)
        if sel in ("All formulas", "Symbols"):
            steps.append(dict(header=True, title="Symbols", tag=""))
            for sym, meaning in part.SYMBOLS:
                steps.append(dict(plain=True, tag="", title="", note=f"{sym:16s} {meaning}"))
        render_log(self.txt, steps, typeset=self.typeset.get())

    def save_txt(self):
        part = self.app.part
        path = filedialog.asksaveasfilename(parent=self.frame, defaultextension=".txt",
                                            initialfile=f"formulas_{part.KEY}.txt", filetypes=[("Text", "*.txt")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            for title, items in part.FORMULAS:
                f.write(f"\n== {title}\n")
                for name, formula, meaning, source in items:
                    f.write(f"  {name}: {formula}\n")
                    if meaning or source:
                        f.write(f"      {meaning}{'  |  source: ' + source if source else ''}\n")
            f.write("\n== Symbols\n")
            for sym, meaning in part.SYMBOLS:
                f.write(f"  {sym:16s} {meaning}\n")
