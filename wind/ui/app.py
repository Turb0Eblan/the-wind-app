"""Main window: part selector and page buttons on top, Calculate and status at the bottom.

Pages live in their own modules (page_*.py). A part (wind.part1, wind.part2) declares
its inputs, calculation, charts and the extra pages it needs; this window only
switches between them."""
import importlib
import json
import os
import traceback
import tkinter as tk
from tkinter import ttk

from .. import part1, part2
from . import theme
from .widgets import GREEN, RED, GREY
from .page_inputs import InputsPage
from .page_tables import TablesPage
from .page_charts import ChartsPage
from .page_report import ReportPage
from .page_formulas import FormulasPage

STATE_FILE = os.path.join(os.path.expanduser("~"), ".wind_blade_state.json")
PARTS = [part1, part2]
COMMON_PAGES = [("Inputs", InputsPage), ("Tables", TablesPage), ("Charts", ChartsPage), ("Report", ReportPage),
                ("Formulas", FormulasPage)]


class App:
    def __init__(self, root):
        self.root = root
        root.geometry("1320x840")
        root.minsize(1000, 640)
        self.parts = {p.KEY: p for p in PARTS}
        self.part = PARTS[0]
        self.params_by = {p.KEY: p.Params() for p in PARTS}
        self.result_by = {p.KEY: None for p in PARTS}
        self.settings = dict(auto_calc=True, remember=True, part=self.part.KEY)
        self.page = None
        self._load_state()
        self.part = self.parts.get(self.settings.get("part"), PARTS[0])

        # ---- brand row: name of the app, part selector
        top = ttk.Frame(root, padding=(24, 16, 24, 4))
        top.pack(side="top", fill="x")
        ttk.Label(top, text="Wind App", style="Brand.TLabel").pack(side="left")
        ttk.Label(top, text="BE Wind Energy, Ense3", style="Muted.TLabel").pack(side="left", padx=(10, 22),
                                                                               pady=(5, 0))
        self.part_var = tk.StringVar(value=self.part.TITLE)
        self.part_btn = ttk.Menubutton(top, text=self.part.TITLE + "   \u25be")
        menu = tk.Menu(self.part_btn, tearoff=False)
        for p in PARTS:
            menu.add_radiobutton(label=p.TITLE, value=p.TITLE, variable=self.part_var,
                                 command=self.switch_part)
        self.part_btn["menu"] = menu
        self.part_btn.pack(side="left")
        self.summary = ttk.Label(top, text="", style="Muted.TLabel", wraplength=720, justify="right")
        self.summary.pack(side="right")

        # ---- navigation row: one pill per page, the current page is filled
        nav = ttk.Frame(root, padding=(20, 8, 24, 4))
        nav.pack(side="top", fill="x")
        self.btn_bar = ttk.Frame(nav)
        self.btn_bar.pack(side="left")
        self.nav_btns = {}

        # ---- footer: options, status of the calculation, Calculate
        bot = ttk.Frame(root, padding=(24, 6, 24, 14))
        bot.pack(side="bottom", fill="x")
        self.auto_var = tk.BooleanVar(value=self.settings["auto_calc"])
        ttk.Checkbutton(bot, text="Calculate after every change", variable=self.auto_var,
                        command=self._store_settings).pack(side="left")
        self.rem_var = tk.BooleanVar(value=self.settings["remember"])
        ttk.Checkbutton(bot, text="Keep inputs between sessions", variable=self.rem_var,
                        command=self._store_settings).pack(side="left", padx=16)
        ttk.Button(bot, text="Calculate", style="Primary.TButton", command=self.calculate).pack(side="right")
        self.status = ttk.Label(bot, text="", foreground=GREY, font=theme.F["small"])
        self.status.pack(side="right", padx=14)

        self.body = ttk.Frame(root)
        self.body.pack(fill="both", expand=True)
        self.pages = {name: cls(self.body, self) for name, cls in COMMON_PAGES}
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        for p in PARTS:                      # results of both parts are ready from the start
            self.calculate(p)
        self.switch_part(self.part)

    # ------------------------------------------------------------ current part
    @property
    def params(self):
        return self.params_by[self.part.KEY]

    @params.setter
    def params(self, value):
        self.params_by[self.part.KEY] = value

    @property
    def result(self):
        return self.result_by[self.part.KEY]

    def page_names(self):
        names = ["Inputs"] + [n for n, _m in self.part.EXTRA_PAGES] + ["Tables", "Charts", "Report", "Formulas"]
        return names

    def switch_part(self, part=None):
        if part is None:
            part = next(p for p in PARTS if p.TITLE == self.part_var.get())
        self.part = part
        self.part_var.set(part.TITLE)
        self.settings["part"] = part.KEY
        self.root.title(part.WINDOW_TITLE)
        for n, mod in part.EXTRA_PAGES:      # pages of this part are created on first use
            if n not in self.pages:
                m = importlib.import_module(f"{__package__}.{mod}")
                self.pages[n] = m.Page(self.body, self)
        self.part_btn.configure(text=part.TITLE + "   \u25be")
        for w in self.btn_bar.winfo_children():
            w.destroy()
        self.nav_btns = {}
        for name in self.page_names():
            b = ttk.Button(self.btn_bar, text=name, style="Nav.TButton", command=lambda n=name: self.show(n))
            b.pack(side="left", padx=(0, 4))
            self.nav_btns[name] = b
        self.update_status()
        self.show(self.page if self.page in self.page_names() else "Inputs")

    def show(self, name):
        for p in self.pages.values():
            p.frame.pack_forget()
        self.pages[name].frame.pack(fill="both", expand=True)
        self.page = name
        for n, b in self.nav_btns.items():
            b.configure(style="NavOn.TButton" if n == name else "Nav.TButton")
        self.pages[name].refresh()

    # ------------------------------------------------------------ calculation
    def changed(self):
        """Called by the pages after an input was edited."""
        if self.auto_var.get():
            self.calculate()
        else:
            n = len(self.params.diff_from_default())
            self.status.configure(text=f"inputs changed ({n} from the task) - press Calculate", foreground=RED)

    def calculate(self, part=None):
        part = part or self.part
        try:
            r = part.run(self.params_by[part.KEY].snapshot())
        except Exception as e:
            traceback.print_exc()
            if part is self.part:
                self.status.configure(text=f"Calculation error: {e}", foreground=RED)
            return
        self.result_by[part.KEY] = r
        if part is self.part and hasattr(self, "pages"):
            self.update_status()
            if self.page in self.pages:
                self.pages[self.page].refresh()

    def update_status(self):
        r = self.result
        if not r:
            self.status.configure(text="not calculated", foreground=RED)
            self.summary.configure(text="")
            return
        nf = len(r["fails"])
        nd = len(self.params.diff_from_default())
        self.status.configure(
            text=f"calculated {r['time']}  ({r['seconds'] * 1000:.0f} ms), {r['n_checks']} checks, "
                 + (f"{nf} to check" if nf else "all OK")
                 + (f", {nd} input(s) changed from the task" if nd else ", task inputs"),
            foreground=RED if nf else GREEN)
        try:
            self.summary.configure(text=self.part.summary(r))
        except Exception as e:
            self.summary.configure(text=f"summary error: {e}")

    # ------------------------------------------------------------ state
    def _store_settings(self):
        self.settings["auto_calc"] = self.auto_var.get()
        self.settings["remember"] = self.rem_var.get()

    def _load_state(self):
        try:
            with open(STATE_FILE, encoding="utf-8") as f:
                d = json.load(f)
            self.settings.update(d.get("settings", {}))
            if self.settings.get("remember"):
                if d.get("params") and "parts" not in d:          # file of the first version (part 1 only)
                    self.params_by["part1"].load_json(d["params"])
                for k, pj in d.get("parts", {}).items():
                    if k in self.params_by:
                        self.params_by[k].load_json(pj)
        except Exception:
            pass

    def on_close(self):
        try:
            self._store_settings()
            d = dict(settings=self.settings)
            if self.settings.get("remember"):
                d["parts"] = {k: p.to_json() for k, p in self.params_by.items()}
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(d, f)
        except Exception:
            pass
        self.root.destroy()


def main():
    root = tk.Tk()
    theme.apply(root)
    App(root)
    root.mainloop()
