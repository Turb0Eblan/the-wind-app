"""Charts page: list of the charts of the current part and the selected chart (matplotlib toolbar)."""
import tkinter as tk
from tkinter import ttk

from .widgets import Plot, RED, GREY


class ChartsPage:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent, padding=(24, 14, 24, 10))
        pw = ttk.PanedWindow(self.frame, orient="horizontal")
        pw.pack(fill="both", expand=True)
        left = ttk.Frame(pw)
        pw.add(left, weight=0)
        ttk.Label(left, text="Charts", style="H1.TLabel").pack(anchor="w")
        self.lb = tk.Listbox(left, width=36, activestyle="none", exportselection=False, relief="flat")
        self.lb.pack(fill="both", expand=True, pady=4)
        self.part_key = None
        self.lb.bind("<<ListboxSelect>>", lambda e: self.refresh())
        ttk.Label(left, text="Toolbar under the chart: zoom, pan, save as PNG / PDF / SVG.",
                  style="Muted.TLabel", wraplength=250).pack(anchor="w")
        self.pl = Plot(pw, 9, 6)
        pw.add(self.pl, weight=1)

    def refresh(self):
        if self.part_key != self.app.part.KEY:
            self.lb.delete(0, "end")
            for name, _f in self.app.part.CHARTS:
                self.lb.insert("end", name)
            self.lb.selection_set(0)
            self.part_key = self.app.part.KEY
        r = self.app.result
        self.pl.fig.clear()
        if r:
            sel = self.lb.curselection()
            name, fn = self.app.part.CHARTS[sel[0] if sel else 0]
            try:
                fn(self.pl.fig, r)
            except Exception as e:
                self.pl.fig.text(0.5, 0.5, f"Chart error: {e}", ha="center", color=RED)
        self.pl.draw()
