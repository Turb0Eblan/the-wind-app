"""All inputs of the blade design, with unit and source.
Scalars are grouped in sections; the airfoil polars (CL, CD) are tables."""
import copy
import json
import os

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")

TASK = "BE1_Rotor_Design.pdf"
NOTES = "EMR lecture notes, ch. 3"

# (key, label, default, unit, source)
SECTIONS = [
    ("rotor", "Rotor and blade elements", [
        ("N", "Number of blades N", 3, "-", TASK + " Q6"),
        ("R", "Rotor radius R (V90: D = 90 m)", 45.0, "m", TASK + " p.1"),
        ("r_hub", "Hub radius r_hub / R", 0.05, "-", TASK + " Fig. 1"),
        ("r_junction", "Junction radius r_j / R (drawing only)", 0.175, "-", TASK + " Fig. 1"),
        ("r_start", "Start of aerodynamic part r / R", 0.15, "-", TASK + " Q5"),
        ("dr", "Element length dr / R", 0.05, "-", TASK + " Q5"),
        ("m", "Number of blade elements m", 17, "-", TASK + " Q5"),
    ]),
    ("design", "Design point", [
        ("a", "Axial induction factor a", 1 / 3, "-", TASK + " Q I.2 (a = 1/3, Betz optimum)"),
        ("re", "Reynolds column of the polars", "2e6", "-", TASK + " Q1 (Re = 2x10^6)"),
        ("alpha_mode", "Design angle of attack: best / stall / value in deg", "best", "-",
         TASK + " Q3 (best L/D)"),
        ("search_max", "Search range for best L/D and stall: 0 ... ", 25.0, "deg", TASK + " Q1 (0 < alpha < 25)"),
        ("search_step", "Search step (0 = table points only)", 0.0, "deg",
         "app option: >0 interpolates the polar linearly"),
    ]),
    ("sweep", "Tip speed ratio sweep", [
        ("lam_min", "Design TSR lambda_R from", 1.0, "-", TASK + " Q I.2"),
        ("lam_max", "Design TSR lambda_R to", 10.0, "-", TASK + " Q I.2"),
        ("lam_step", "Design TSR step", 1.0, "-", TASK + " Q I.2"),
        ("fine_min", "Smooth curves: lambda_R from", 0.5, "-", "app option (charts only)"),
        ("fine_max", "Smooth curves: lambda_R to", 15.0, "-", "app option (charts only)"),
        ("fine_step", "Smooth curves: step", 0.1, "-", "app option (charts only)"),
    ]),
    ("case", "Q12 case study", [
        ("lam", "Design TSR of the case study", 7.0, "-", TASK + " Q12"),
        ("alpha_b", "Q12a: second angle of attack (stall / best / value)", "stall", "-", TASK + " Q12a"),
        ("a_b", "Q12b: second induction factor", 0.2, "-", TASK + " Q12b"),
    ]),
    ("match", "Q8 / Q9 chord matching", [
        ("q8_N", "Q8 slow turbine: N used in the table", 3, "-", TASK + " Q8 (take one of your tables)"),
        ("q8_rd", "Q8: r/R where the chord is measured (tip)", 0.975, "-", TASK + " Q8 (last element)"),
        ("q8_c", "Q8: chord c/R measured on Fig. 2", 0.30, "-", "measure on Fig. 2 and enter here"),
        ("q9_N", "Q9 fast turbine: N", 3, "-", TASK + " Q9"),
        ("q9_rd", "Q9: r/R where the chord is measured (mid span)", 0.5, "-", TASK + " Q9 (r/R around 0.5)"),
        ("q9_c", "Q9: chord c/R measured on Fig. 1", 0.045, "-", "measure on Fig. 1 and enter here"),
    ]),
    ("power", "V90 power curve (dimensional)", [
        ("rho", "Air density rho", 1.225, "kg/m3", "ISA sea level"),
        ("nu", "Kinematic viscosity nu (Reynolds check)", 1.5e-5, "m2/s", "air at 15 C"),
        ("Pn", "Rated power P_n", 2000.0, "kW", TASK + " p.1"),
        ("v_in", "Cut-in wind speed", 4.0, "m/s", TASK + " p.1"),
        ("v_out", "Cut-out wind speed", 25.0, "m/s", TASK + " p.1"),
        ("lam_op", "Operating TSR of the power curve", 7.0, "-", "app option (design of Q12)"),
    ]),
]


def read_polar(path):
    """Tab separated file: first row 'alpha  R=1e4 ...', then alpha and one value per Re."""
    with open(path, encoding="utf-8-sig") as f:
        lines = [ln.rstrip("\n") for ln in f if ln.strip()]
    head = [h.strip() for h in lines[0].split("\t") if h.strip()]
    cols = ["alpha"] + [h.replace("R=", "") for h in head[1:]]
    rows = []
    for ln in lines[1:]:
        vals = [v.strip() for v in ln.replace(",", ".").split("\t") if v.strip()]
        if not vals:
            continue
        rows.append([float(v) for v in vals[:len(cols)]])
    return cols, rows


def _default_tables():
    t = {}
    for key, fn, title in (("CL", "CL_NACA18.txt", "Lift coefficient CL (NACA 0018)"),
                           ("CD", "CD_NACA18.txt", "Drag coefficient CD (NACA 0018)")):
        cols, rows = read_polar(os.path.join(DATA_DIR, fn))
        t[key] = dict(title=title, source=fn + " (course file, Chamilo)", columns=cols, rows=rows)
    t["TSR"] = dict(title="Typical design TSR of rotor types (lambda at CP max, usable range)",
                    source="CPcures_WindTurbines.png (course file), read on the chart",
                    columns=["rotor type", "lambda at CPmax", "lambda min", "lambda max", "CP max"],
                    rows=[["Savonius", 0.8, 0.0, 1.4, 0.15],
                          ["American wind turbine", 1.0, 0.3, 2.0, 0.30],
                          ["Dutch windmill", 2.4, 1.4, 3.5, 0.28],
                          ["Darrieus", 5.0, 3.4, 7.4, 0.40],
                          ["Three-blade rotor", 7.2, 5.3, 11.3, 0.49],
                          ["Two-blade rotor", 10.3, 7.0, 14.6, 0.47],
                          ["One-blade rotor", 15.2, 9.1, 18.0, 0.42]])
    return t


class Params:
    def __init__(self):
        self.sections = []
        for name, title, items in SECTIONS:
            self.sections.append((name, title, [dict(key=k, label=lab, value=v, unit=u, source=s)
                                                for k, lab, v, u, s in items]))
        self.tables = _default_tables()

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
        base = Params()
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
