"""Inputs of Part 2 (annual energy yield), with unit and source.
Tables: wind speed distributions of the two sites, CP(lambda_R) of the rotor and the
S-curve coefficients of rotor-2."""
import os

from ..core.params import BaseParams, DATA_DIR as _ROOT, read_table

DATA_DIR = os.path.join(_ROOT, "part2")
TASK = "BE2_Energy_Yield_SGB.pdf"

# (key, label, default, unit, source)
SECTIONS = [
    ("site", "Air and sites", [
        ("rho", "Air density rho", 1.2, "kg/m3", TASK + " p.1"),
        ("hours", "Hours in a year (load factor)", 8760, "h", TASK + " Q6 (365 x 24)"),
    ]),
    ("rotor", "Rotor-0 (D = 110 m, variable speed)", [
        ("D", "Rotor diameter D", 110.0, "m", TASK + " Q4"),
        ("v_in", "Cut-in wind speed", 4, "m/s", TASK + " Q4"),
        ("v_out", "Cut-out wind speed", 25, "m/s", TASK + " Q4"),
        ("cp_mode", "CP max: 'table' (best table point) or 'fit' (parabola through the 3 best points)", "table", "-",
         TASK + " Table 2"),
        ("eta", "Global efficiency P_elec / P_rotor", 0.9, "-", TASK + " Q12"),
    ]),
    ("choice", "Q8 choice of the nominal speed v_n", [
        ("vn_off", "North Sea: v_n ('auto' or a value)", "auto", "m/s", "auto = highest E with LF >= target"),
        ("lf_off", "North Sea: target load factor (offshore)", 0.45, "-",
         "internet search: offshore LF about 40-50 % (task: may be a little lower)"),
        ("vn_on", "Dakhla: v_n ('auto' or a value)", "auto", "m/s", "auto = highest E with LF >= target"),
        ("lf_on", "Dakhla: target load factor (onshore)", 0.35, "-",
         "internet search: onshore LF about 25-35 %, good sites up to ~45 %"),
        ("pn_max", "Most powerful commercial turbine (limit on P_n)", 15.0, "MW",
         "internet search, e.g. Vestas V236-15.0 MW - update with what you find"),
    ]),
    ("rotor1", "Q11 rotor-1 (North Sea, same P_n, larger D')", [
        ("vn1", "v_n' of rotor-1 ('auto' or an integer)", "auto", "m/s", "auto = smallest v_n' with D' <= D' max"),
        ("d_max", "Largest commercial rotor diameter D' max", 236.0, "m",
         "internet search, e.g. Vestas V236-15.0 MW - update with what you find"),
    ]),
    ("drag", "Q12 rotor drag F_x", [
        ("n_iter", "Number of CT iterations", 10, "-", TASK + " Q12 (~10)"),
    ]),
    ("scurve", "Q13-Q15 S-shape power curve (rotor-2)", [
        ("half", "Half width of the S range (v_n' - h ... v_n' + h)", 3.0, "m/s", TASK + " Q13 (3 m/s)"),
        ("scale", "Scale of the S coefficients (1 = table 4)", 1.0, "-", "app option, see 'S-curve sensitivity'"),
        ("max_loss", "Accepted energy loss vs rotor-1 (for the best scale)", 5.0, "%", "app option (Q14: without losing too much power)"),
    ]),
]


def _default_tables():
    t = {}
    for key, fn, title in (("wind_off", "Offshore_WS_distribution.txt", "North Sea (offshore) wind speed distribution"),
                           ("wind_on", "Onshore_WS_distribution.txt", "Dakhla (onshore) wind speed distribution")):
        cols, rows = read_table(os.path.join(DATA_DIR, fn))
        t[key] = dict(title=title, source=fn + " (course file, Chamilo)", columns=["v1 (m/s)", "hours (h/year)"],
                      rows=[[int(r[0]), int(r[1])] for r in rows])
    t["cp"] = dict(title="Power coefficient CP(lambda_R) of the rotor (electrical)", source=TASK + " Table 2",
                   columns=["lambda_R", "CP"],
                   rows=[[1, 0.006], [2, 0.014], [3, 0.046], [4, 0.131], [5, 0.247], [6, 0.352], [7, 0.423],
                         [8, 0.450], [9, 0.433], [10, 0.379], [11, 0.293], [12, 0.183], [13, 0.055], [14, -0.086]])
    t["s_coef"] = dict(title="S-curve coefficients (P_rotor-1 - P) / (P_n - P_min) (Table 4, line 3)",
                       source=TASK + " Table 4", columns=["(v - v_min)/6 (x 6)", "coefficient"],
                       rows=[[0, 0.0], [1, 0.03], [2, 0.12], [3, 0.30], [4, 0.12], [5, 0.03], [6, 0.0]])
    return t


class Params(BaseParams):
    SECTIONS = SECTIONS
    INPUT_TABLES = ["wind_off", "wind_on", "cp", "s_coef"]

    def default_tables(self):
        return _default_tables()
