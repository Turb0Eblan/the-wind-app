"""Tables page: every result table of the current part, with best values highlighted; CSV export."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from .widgets import make_table, fill_table, export_csv, legend, GREY
from .export import export_everything


class TablesPage:
    def __init__(self, parent, app):
        self.app = app
        self.frame = ttk.Frame(parent, padding=(24, 14, 24, 10))
        bar = ttk.Frame(self.frame)
        bar.pack(fill="x")
        ttk.Label(bar, text="Result tables", style="H1.TLabel").pack(side="left", padx=(0, 10))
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
        self.note = ttk.Label(self.frame, text="", style="Muted.TLabel")
        self.note.pack(anchor="w")
        self.legend_box = ttk.Frame(self.frame)
        self.legend_box.pack(anchor="w", pady=(2, 0))
        self.part_key = None

    def refresh(self):
        if self.part_key != self.app.part.KEY:
            for w in self.legend_box.winfo_children():
                w.destroy()
            legend(self.legend_box, *self.app.part.LEGEND).pack(anchor="w")
            self.part_key = self.app.part.KEY
        r = self.app.result
        if not r:
            return
        names = list(r["tables"])
        self.cb["values"] = names
        if self.var.get() not in names:
            self.var.set(next((n for n in names if n.startswith(self.app.part.DEFAULT_TABLE)), names[0]))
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
        fill_table(self.tv, cols, rows, marks=r.get("marks", {}).get(self.var.get()))
        self.note.configure(text=self.app.part.table_note(self.var.get()))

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
        export_everything(r, self.app.part.CHARTS, d)
        messagebox.showinfo("Export", f"{len(r['tables'])} tables (CSV), {len(self.app.part.CHARTS)} charts (PNG), "
                            f"the calculation log and the inputs were written to\n{d}", parent=self.frame)
