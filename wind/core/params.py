"""Inputs container shared by every part: scalar inputs grouped in sections
(key, label, value, unit, source) and editable tables (columns + rows).
A part defines SECTIONS and default_tables() in a subclass."""
import copy
import json
import os

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data")


def read_table(path):
    """Tab separated text file: first row = column names, then numbers."""
    with open(path, encoding="utf-8-sig") as f:
        lines = [ln.rstrip("\n") for ln in f if ln.strip()]
    head = [h.strip() for h in lines[0].split("\t") if h.strip()]
    rows = []
    for ln in lines[1:]:
        vals = [v.strip() for v in ln.replace(",", ".").split("\t") if v.strip()]
        if vals:
            rows.append([float(v) for v in vals[:len(head)]])
    return head, rows


class BaseParams:
    SECTIONS = []          # [(name, title, [(key, label, default, unit, source), ...]), ...]
    INPUT_TABLES = []      # tables shown and edited on the Inputs page

    def __init__(self):
        self.sections = []
        for name, title, items in self.SECTIONS:
            self.sections.append((name, title, [dict(key=k, label=lab, value=v, unit=u, source=s)
                                                for k, lab, v, u, s in items]))
        self.tables = self.default_tables()

    def default_tables(self):
        return {}

    # ---- scalar access "section.key"
    def _item(self, full):
        sec, key = full.split(".", 1)
        for n, _t, items in self.sections:
            if n == sec:
                for it in items:
                    if it["key"] == key:
                        return it
        raise KeyError(full)

    def __getitem__(self, full):
        return self._item(full)["value"]

    def set(self, full, value):
        self._item(full)["value"] = value

    def label(self, full):
        it = self._item(full)
        return it["label"], it["unit"]

    def snapshot(self):
        return copy.deepcopy(self)

    def diff_from_default(self):
        base = type(self)()
        out = []
        for (n, _t, items), (_n, _t2, bitems) in zip(self.sections, base.sections):
            for it, b in zip(items, bitems):
                if it["value"] != b["value"]:
                    out.append((f"{n}.{it['key']}", b["value"], it["value"]))
        for k, t in self.tables.items():
            bt = base.tables[k]
            if t["columns"] != bt["columns"] or t["rows"] != bt["rows"]:
                nd = sum(1 for r, s in zip(t["rows"], bt["rows"]) for x, y in zip(r, s) if x != y)
                nd += abs(len(t["rows"]) - len(bt["rows"]))
                out.append((f"table.{k}", "course file", f"{nd} cell(s)/row(s) edited"))
        return out

    def to_json(self):
        return dict(values={f"{n}.{it['key']}": it["value"] for n, _t, items in self.sections for it in items},
                    tables={k: dict(columns=t["columns"], rows=t["rows"]) for k, t in self.tables.items()})

    def load_json(self, d):
        for k, v in d.get("values", {}).items():
            try:
                self.set(k, v)
            except KeyError:
                pass
        for k, t in d.get("tables", {}).items():
            if k in self.tables and t.get("rows"):
                self.tables[k]["columns"] = t["columns"]
                self.tables[k]["rows"] = t["rows"]

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_json(), f, indent=1)

    def load(self, path):
        with open(path, encoding="utf-8") as f:
            self.load_json(json.load(f))
