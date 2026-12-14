"""Inputs page: every scalar input of the current part (by section) and its editable tables."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from ..core.calc import fmt
from .widgets import make_table, set_columns, conv, inline_edit, RED, GREY


class InputsPage:
    def __init__(self, parent, app):
        self.app = app
        self.part_key = None
        self.frame = ttk.Frame(parent, padding=(24, 14, 24, 10))
        bar = ttk.Frame(self.frame)
        bar.pack(fill="x")
        ttk.Label(bar, text="Inputs", style="H1.TLabel").pack(side="left")
        ttk.Label(bar, text="  double-click a value to edit (Enter to confirm, Esc to cancel); changed values are blue",
                  style="Muted.TLabel").pack(side="left")
        ttk.Button(bar, text="Reset all to task values", command=self.reset).pack(side="right")
        ttk.Button(bar, text="Load...", command=self.load).pack(side="right", padx=4)
        ttk.Button(bar, text="Save...", command=self.save).pack(side="right")
        self.changed_lbl = ttk.Label(bar, text="", foreground=RED)
        self.changed_lbl.pack(side="right", padx=10)

        pw = ttk.PanedWindow(self.frame, orient="horizontal")
        pw.pack(fill="both", expand=True, pady=4)
        self.sec = tk.Listbox(pw, width=36, activestyle="none", exportselection=False, relief="flat")
        pw.add(self.sec, weight=0)
        self.sec.bind("<<ListboxSelect>>", lambda e: self.show_sel())
        right = ttk.Frame(pw)
        pw.add(right, weight=1)
        self.src = ttk.Label(right, text="", style="Muted.TLabel")
        self.src.pack(anchor="w")
        tf, self.tv = make_table(right, height=24)
        tf.pack(fill="both", expand=True)
        self.tv.bind("<Double-1>", self.edit)
        rb = ttk.Frame(right)
        rb.pack(fill="x", pady=4)
        self.add_btn = ttk.Button(rb, text="Add row", command=self.add_row)
        self.del_btn = ttk.Button(rb, text="Delete row", command=self.del_row)
        self.hint = ttk.Label(rb, text="", style="Muted.TLabel")
        self.hint.pack(side="right")
        self.items = []
        self.cur = None

    def _build_list(self):
        P = self.app.params
        self.items = [("sec", n, t) for n, t, _ in P.sections]
        for name in P.INPUT_TABLES:
            self.items.append(("tab", name, "Table: " + P.tables[name]["title"].split("(")[0].strip()))
        self.items.append(("all", "", "All scalar inputs (one list)"))
        self.sec.delete(0, "end")
        for _k, _n, title in self.items:
            self.sec.insert("end", title)
        self.sec.selection_set(0)
        self.cur = self.items[0]
        self.part_key = self.app.part.KEY

    def refresh(self):
        if self.part_key != self.app.part.KEY:
            self._build_list()
        self.show_sel()

    def show_sel(self):
        sel = self.sec.curselection()
        if sel:
            self.cur = self.items[sel[0]]
        kind, name, _ = self.cur
        P = self.app.params
        base = type(P)()
        self.tv.delete(*self.tv.get_children())
        self.add_btn.pack_forget()
        self.del_btn.pack_forget()
        if kind in ("sec", "all"):
            set_columns(self.tv, ["parameter", "value", "unit", "source"], [420, 140, 70, 430])
            for (n, _title, items), (_n, _t, bitems) in zip(P.sections, base.sections):
                if kind == "sec" and n != name:
                    continue
                for it, b in zip(items, bitems):
                    tag = ("changed",) if it["value"] != b["value"] else ()
                    v = it["value"]
                    shown = fmt(v, 6) if isinstance(v, float) else str(v)
                    self.tv.insert("", "end", iid=f"{n}.{it['key']}", values=[it["label"], shown, it["unit"],
                                                                              it["source"]], tags=tag)
            self.src.configure(text=self.app.part.INPUT_NOTE)
            self.hint.configure(text="")
        else:
            t = P.tables[name]
            first = 220 if any(isinstance(r[0], str) for r in t["rows"]) else 110
            set_columns(self.tv, t["columns"], [first] + [110] * (len(t["columns"]) - 1))
            bt = base.tables[name]["rows"]
            hits = (self.app.result or {}).get("marks", {}).get(name, {}).get("rows", {})
            for j, row in enumerate(t["rows"]):
                tag = ("changed",) if j >= len(bt) or row != bt[j] else ((hits[j],) if j in hits else ())
                self.tv.insert("", "end", iid=str(j), values=[fmt(v, 5) if not isinstance(v, str) else v for v in row],
                               tags=tag)
            self.src.configure(text=t["title"] + "   |   source: " + t["source"])
            self.add_btn.pack(side="left")
            self.del_btn.pack(side="left", padx=4)
            self.hint.configure(text=self.app.part.INPUT_TABLE_HINTS.get(name, ""))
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
                P.set(row, conv(val, P[row]))
                self.show_sel()
                self.app.changed()
            inline_edit(self.tv, row, 1, done)
        else:
            ci = int(self.tv.identify_column(ev.x)[1:]) - 1
            r = P.tables[name]["rows"][int(row)]
            if ci >= len(r):
                return

            def done(val):
                r[ci] = conv(val, r[ci])
                self.show_sel()
                self.app.changed()
            inline_edit(self.tv, row, ci, done)

    def add_row(self):
        _kind, name, _ = self.cur
        t = self.app.params.tables[name]
        sel = self.tv.selection()
        j = int(sel[0]) if sel else len(t["rows"]) - 1
        t["rows"].insert(j + 1, list(t["rows"][j]) if t["rows"] else [0] * len(t["columns"]))
        self.show_sel()
        self.app.changed()

    def del_row(self):
        _kind, name, _ = self.cur
        sel = self.tv.selection()
        if sel:
            del self.app.params.tables[name]["rows"][int(sel[0])]
            self.show_sel()
            self.app.changed()

    def reset(self):
        if messagebox.askyesno("Reset", f"Reset every input and table of {self.app.part.TITLE} to the task values?",
                               parent=self.frame):
            self.app.params = type(self.app.params)()
            self.show_sel()
            self.app.changed()

    def save(self):
        path = filedialog.asksaveasfilename(parent=self.frame, defaultextension=".json",
                                            initialfile=f"wind_{self.app.part.KEY}_inputs.json",
                                            filetypes=[("JSON", "*.json")])
        if path:
            self.app.params.save(path)

    def load(self):
        path = filedialog.askopenfilename(parent=self.frame, filetypes=[("JSON", "*.json")])
        if path:
            p = type(self.app.params)()
            p.load(path)
            self.app.params = p
            self.show_sel()
            self.app.changed()
