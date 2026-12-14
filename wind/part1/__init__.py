"""Part 1 - Blade design and effect of the tip speed ratio on CP (BE1_Rotor_Design.pdf).
Everything the user interface needs to know about this part is declared here."""
from ..core.calc import fmt
from .params import Params
from .engine import run
from .charts import CHARTS
from .formulas import FORMULAS, SYMBOLS  # noqa: F401  (Formulas page)
from .questions import QUESTIONS  # noqa: F401  (Report page)

KEY = "part1"
TITLE = "Part 1 - Blade design"
WINDOW_TITLE = "Wind turbine blade design - NACA 0018 rotor (BE Wind Energy part 1)"

# pages shown only for this part (name, module in wind.ui)
EXTRA_PAGES = [("Airfoil data", "page_airfoil")]

REPORT_SECTIONS = [("all", "All sections"), ("I.1", "I.1 Airfoil, best L/D (Q1-Q4)"),
                   ("I.2", "I.2 Blade elements, chord, twist (Q5-Q7)"), ("I.2b", "Q8-Q9 TSR from a measured chord"),
                   ("I.2c", "Q10 Blade surface S_B/S_D"), ("I.3", "I.3 CT, CM, CP (Q11)"),
                   ("Q12", "Q12 Case study"), ("PW", "Power curve (V90 size)")]

LEGEND = ([("best choice", "best"), ("stall", "stall")], "best value of the column (max CP, max CL/CD, min blade surface)")

INPUT_NOTE = "Scalar inputs. Fractions such as 1/3 are accepted. Angle modes: 'best', 'stall' or a number in degrees."
INPUT_TABLE_HINTS = {"TSR": "green: rotor types whose range contains the lambda_R found in Q8 / Q9"}
DEFAULT_TABLE = "Q6"


def summary(r):
    best, st = r["best"], r["stall"]
    q = r["q12"]["base"]
    return (f"alpha_opt = {fmt(best[0])} deg (CL/CD = {fmt(best[3])}), alpha_stall = {fmt(st[0])} deg,  "
            f"design alpha = {fmt(r['alpha'])} deg  |  lambda_R = {fmt(q['lamR'])}: CP = {q['CP']:.4f}, "
            f"CT = {q['CT']:.4f}, S_B/S_D = {q['SB'] * 100:.2f} %")


def table_note(name):
    if name.startswith("Q6") or "Blade table" in name:
        return ("angles in degrees; c (m) = c/R x R;  W2/v1^2 = (1 - a)^2 + lambda_i^2;  "
                "CM term = W2 c/R r/R (CL sin beta - CD cos beta);  CT term = W2 c/R (CL cos beta + CD sin beta)")
    return ""
