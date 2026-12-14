"""Part 2 - Annual energy yield (BE2_Energy_Yield_SGB.pdf).
Everything the user interface needs to know about this part is declared here."""
from ..core.calc import fmt
from .params import Params
from .engine import run
from .charts import CHARTS
from .formulas import FORMULAS, SYMBOLS  # noqa: F401  (Formulas page)
from .questions import QUESTIONS  # noqa: F401  (Report page)

KEY = "part2"
TITLE = "Part 2 - Annual energy yield"
WINDOW_TITLE = "Wind turbine annual energy yield - North Sea / Dakhla (BE Wind Energy part 2)"

EXTRA_PAGES = []

REPORT_SECTIONS = [("all", "All sections"), ("II.1", "II.1 Wind potential (Q1-Q3)"),
                   ("II.2", "II.2 v_n, E, LF, P_n (Q4-Q7)"), ("Q8", "Q8-Q9 Choice of v_n"),
                   ("II.3", "II.3 Rotor-1, larger D (Q10-Q11)"), ("Q12", "Q12 Rotor drag F_x"),
                   ("II.4", "II.4 S-shape power curve (Q13-Q15)")]

LEGEND = ([("chosen / best", "best"), ("most frequent speed / maximum drag", "stall")],
          "best value of the column (max E, max LF, min F_x max)")

INPUT_NOTE = ("Scalar inputs. v_n and v_n' accept 'auto' or a number. Load factor targets and the commercial "
              "limits come from an internet search: put your own values.")
INPUT_TABLE_HINTS = {"s_coef": "line 3 of Table 4; adapt it in Q14 (or use the scale k in the S-curve inputs)"}
DEFAULT_TABLE = "Q9"


def summary(r):
    o, n = r["choice"]["off"], r["choice"]["on"]
    r1 = r["rotor1"]
    return (f"North Sea v_n = {fmt(o['vn'])} m/s, P_n = {o['Pn'] / 1e6:.2f} MW, LF = {o['LF'] * 100:.1f} %  |  "
            f"Dakhla v_n = {fmt(n['vn'])} m/s, P_n = {n['Pn'] / 1e6:.2f} MW, LF = {n['LF'] * 100:.1f} %  |  "
            f"rotor-1 D' = {r1['D']:.0f} m, E' = {r1['E'] / 1e9:.1f} GWh")


def table_note(name):
    if name.startswith(("Q12", "Q14 Drag")):
        return "CP rotor = CP elec / eta;  CT_i = 2 CP / (1 + sqrt(1 - CT_(i-1)));  F_x = CT 0.5 rho S v1^2"
    if name.startswith("Q7"):
        return "Omega = lambda_opt v_n / R (rpm);  E_adim = E / E(v_n = v_cut-out);  LF = E / (P_n x 8760)"
    return ""
