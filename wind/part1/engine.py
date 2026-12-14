"""Blade design of a HAWT (EMR lecture notes ch. 3, BE1 rotor design).

Every result is written to the calculation log with its formula, so the
Report page shows how it was obtained. Equation numbers refer to the
lecture notes (P.-L. Delafin, after T. Maitre)."""
import math
import time

import numpy as np

from ..core.calc import Log, fmt

DEG = math.pi / 180


# ------------------------------------------------------------------ airfoil
def polar(P):
    """alpha, CL, CD at the Reynolds column chosen in the parameters."""
    re = str(P["design.re"]).strip().replace("R=", "")
    out = {}
    for k in ("CL", "CD"):
        t = P.tables[k]
        cols = [str(c).strip() for c in t["columns"]]
        if re not in cols:
            try:
                target = float(re)
                j = next(i for i, c in enumerate(cols[1:], 1) if abs(float(c) - target) < 1e-6 * target)
            except (ValueError, StopIteration):
                raise ValueError(f"Reynolds column '{re}' not found in table {k}. Columns: {', '.join(cols[1:])}")
        else:
            j = cols.index(re)
        rows = sorted((r for r in t["rows"] if len(r) > j), key=lambda r: float(r[0]))
        out[k] = (np.array([float(r[0]) for r in rows]), np.array([float(r[j]) for r in rows]))
    al_l, cl = out["CL"]
    al_d, cd = out["CD"]
    if len(al_l) != len(al_d) or np.any(al_l != al_d):
        cd = np.interp(al_l, al_d, cd)            # CD put on the alpha points of CL
    return al_l, cl, cd


def coeffs(alpha_tab, cl_tab, cd_tab, alpha):
    return float(np.interp(alpha, alpha_tab, cl_tab)), float(np.interp(alpha, alpha_tab, cd_tab))


def search_grid(alpha_tab, amax, step):
    if step and step > 0:
        g = np.arange(0.0, amax + 1e-9, step)
    else:
        g = alpha_tab[(alpha_tab >= 0) & (alpha_tab <= amax + 1e-9)]
    return g


def best_ldr(alpha_tab, cl_tab, cd_tab, amax, step):
    g = search_grid(alpha_tab, amax, step)
    g = g[g > 0]
    cl = np.interp(g, alpha_tab, cl_tab)
    cd = np.interp(g, alpha_tab, cd_tab)
    ldr = cl / cd
    i = int(np.argmax(ldr))
    return float(g[i]), float(cl[i]), float(cd[i]), float(ldr[i])


def stall(alpha_tab, cl_tab, cd_tab, amax, step):
    """Stall: first angle where CL stops increasing (first maximum of CL)."""
    g = search_grid(alpha_tab, amax, step)
    cl = np.interp(g, alpha_tab, cl_tab)
    i = int(np.argmax(cl))
    for k in range(1, len(g) - 1):
        if cl[k] >= cl[k - 1] and cl[k + 1] < cl[k]:
            i = k
            break
    a = float(g[i])
    c_l, c_d = coeffs(alpha_tab, cl_tab, cd_tab, a)
    return a, c_l, c_d, c_l / c_d


# ------------------------------------------------------------------ blade
def elements(P):
    m = int(P["rotor.m"])
    r0 = float(P["rotor.r_start"])
    dr = float(P["rotor.dr"])
    rd = r0 + dr * (np.arange(m) + 0.5)
    return rd, dr


def chord(rd, lamR, a, N, CL, CD):
    """Eq. 47: c/R = 8 pi r/R a(1-a) / (N CL) / ((lambda + (1-a) CD/CL) sqrt(lambda^2 + (1-a)^2))."""
    lam = rd * lamR
    return 8 * math.pi * rd * a * (1 - a) / (N * CL) / ((lam + (1 - a) * CD / CL) * np.sqrt(lam ** 2 + (1 - a) ** 2))


def design(lamR, a, alpha, CL, CD, N, rd, dr, label=""):
    lam = rd * lamR
    beta = np.arctan((1 - a) / lam)                         # Eq. 35
    bt = beta - alpha * DEG                                 # Eq. 34
    c = chord(rd, lamR, a, N, CL, CD)                       # Eq. 47
    w2 = (1 - a) ** 2 + lam ** 2                            # (W / v1)^2
    ftan = CL * np.sin(beta) - CD * np.cos(beta)
    fax = CL * np.cos(beta) + CD * np.sin(beta)
    cm_i = w2 * c * rd * ftan
    ct_i = w2 * c * fax
    CM = N * dr / math.pi * float(np.sum(cm_i))             # Eq. 51
    CT = N * dr / math.pi * float(np.sum(ct_i))             # Eq. 54
    CP = CM * lamR                                          # Eq. 55
    sb_i = c * dr * np.cos(bt)
    SB = N / math.pi * float(np.sum(sb_i))                  # Q10
    return dict(label=label, lamR=lamR, a=a, alpha=alpha, CL=CL, CD=CD, N=N, rd=rd, dr=dr, lam=lam,
                beta=beta / DEG, bt=bt / DEG, c=c, w2=w2, cm_i=cm_i, ct_i=ct_i, sb_i=sb_i,
                CM=CM, CT=CT, CP=CP, SB=SB)


def design_table(d, R):
    cols = ["i", "r/R", "lambda_i", "beta (deg)", "alpha (deg)", "beta_t (deg)", "CL", "CD", "c/R", "c (m)",
            "W2/v1^2", "CM term", "CT term"]
    rows = []
    for i in range(len(d["rd"])):
        rows.append([i + 1, round(float(d["rd"][i]), 4), float(d["lam"][i]), float(d["beta"][i]), d["alpha"],
                     float(d["bt"][i]), d["CL"], d["CD"], float(d["c"][i]), float(d["c"][i]) * R,
                     float(d["w2"][i]), float(d["cm_i"][i]), float(d["ct_i"][i])])
    return cols, rows


def solve_lambda(c_target, rd, a, N, CL, CD, lo=0.02, hi=60.0):
    """lambda_R that gives the chord c_target at r/R = rd (chord decreases with lambda_R)."""
    f = lambda L: float(chord(np.array([rd]), L, a, N, CL, CD)[0]) - c_target
    if f(lo) < 0 or f(hi) > 0:
        return None
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if f(mid) > 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _alpha_from(mode, best, st):
    m = str(mode).strip().lower()
    if m.startswith("best"):
        return best[0], "best L/D"
    if m.startswith("stall"):
        return st[0], "stall"
    return float(m.replace(",", ".")), "user value"


def _tsr_type(P, lam):
    hits = [r[0] for r in P.tables["TSR"]["rows"] if float(r[2]) <= lam <= float(r[3])]
    return ", ".join(hits) if hits else "none of the reference rotors"


# ------------------------------------------------------------------ run
def run(P):
    t0 = time.time()
    L = Log()
    tables = {}
    res = dict(params=P, log=L, tables=tables, time=time.strftime("%H:%M:%S"))
    N = int(P["rotor.N"])
    R = float(P["rotor.R"])
    a = float(P["design.a"])
    amax = float(P["design.search_max"])
    step = float(P["design.search_step"])

    # ============================================================ Q I.1
    L.head("I.1", "Question I.1 - Airfoil NACA 0018, best lift-to-drag ratio")
    al, cl, cd = polar(P)
    ldr = np.where(cd > 0, cl / np.where(cd > 0, cd, 1), np.nan)
    res["airfoil"] = dict(alpha=al, CL=cl, CD=cd, LDR=ldr)
    L.add("I.1", "Reynolds column used", "", f"Re = {P['design.re']}", note=f"{len(al)} angles from "
          f"{al.min():g} to {al.max():g} deg")
    tables["Airfoil polar (chosen Re)"] = (["alpha (deg)", "CL", "CD", "CL/CD"],
                                          [[float(x), float(y), float(z), float(w)] for x, y, z, w in zip(al, cl, cd, ldr)])
    best = best_ldr(al, cl, cd, amax, step)
    st = stall(al, cl, cd, amax, step)
    res["best"], res["stall"] = best, st
    how = "table points" if not step else f"linear interpolation every {fmt(step)} deg"
    L.add("I.1", "Q2 Stall angle: first maximum of CL (beyond it the flow separates from the suction side, "
          "CL drops and CD rises)", f"alpha_stall = argmax CL(alpha), 0 <= alpha <= {fmt(amax)}", st[0], "deg",
          note=f"search on {how}")
    L.add("I.1", "    lift at stall", "CL_stall = CL(alpha_stall)", st[1])
    L.add("I.1", "    drag at stall", "CD_stall = CD(alpha_stall)", st[2])
    L.add("I.1", "    lift-to-drag ratio at stall", f"CL/CD = {fmt(st[1])} / {fmt(st[2])}", st[3])
    L.add("I.1", "Q3 Angle of best lift-to-drag ratio", f"alpha_opt = argmax CL/CD, 0 < alpha <= {fmt(amax)}",
          best[0], "deg", status="chosen", note=f"search on {how}")
    L.add("I.1", "    lift at alpha_opt", "CL_opt = CL(alpha_opt)", best[1])
    L.add("I.1", "    drag at alpha_opt", "CD_opt = CD(alpha_opt)", best[2])
    L.add("I.1", "    best lift-to-drag ratio", f"CL/CD = {fmt(best[1])} / {fmt(best[2])}", best[3])
    tables["Q4 Stall and best L/D"] = (["case", "alpha (deg)", "CL", "CD", "CL/CD"],
                                       [["stall", st[0], st[1], st[2], st[3]],
                                        ["best L/D", best[0], best[1], best[2], best[3]]])

    alpha, alpha_how = _alpha_from(P["design.alpha_mode"], best, st)
    CL, CD = coeffs(al, cl, cd, alpha)
    res["alpha"], res["CL"], res["CD"] = alpha, CL, CD
    L.add("I.1", f"Design angle of attack used for the blade ({alpha_how})", "alpha = alpha_design", alpha, "deg", status="chosen")
    L.add("I.1", "    coefficients at the design angle", f"CL = {fmt(CL)}, CD = {fmt(CD)}, CL/CD", CL / CD)

    # ============================================================ Q I.2
    L.head("I.2", "Question I.2 - Blade elements, chord and twist")
    rd, dr = elements(P)
    r0 = float(P["rotor.r_start"])
    L.add("I.2", "Q5 Centre of element i (m elements of length dr from r_start)",
          f"r_d,i = r_i/R = {fmt(r0)} + (i - 0.5) x {fmt(dr)}, i = 1 ... {len(rd)}", None,
          note="r/R = " + "  ".join(f"{x:.3f}" for x in rd))
    end = r0 + dr * len(rd)
    L.add("I.2", "    last element ends at", f"r_start + m x dr = {fmt(r0)} + {len(rd)} x {fmt(dr)}", end, "x R",
          status="OK" if abs(end - 1) < 1e-9 else "check", note="" if abs(end - 1) < 1e-9 else
          "the blade does not end at the tip: check r_start, dr and m")
    L.add("I.2", "Local speed ratio (Eq. 36)", "lambda_i = r_d,i x lambda_R")
    L.add("I.2", "Flow angle (Eq. 35)", f"beta_i = atan((1 - a) / lambda_i), a = {fmt(a)}")
    L.add("I.2", "Twist angle (Eq. 34)", f"beta_t,i = beta_i - alpha = beta_i - {fmt(alpha)}", unit="deg")
    L.add("I.2", "Chord (Eq. 47)", "c_i/R = 8 pi r_d,i a (1 - a) / (N CL) x 1 / ((lambda_i + (1 - a) CD/CL) "
          "sqrt(lambda_i^2 + (1 - a)^2))", note=f"N = {N}, CL = {fmt(CL)}, CD = {fmt(CD)}; "
          "with a = 1/3 it is Eq. 48: c/R = 16 pi r/R / (9 N CL (lambda + 2/3 CD/CL) sqrt(lambda^2 + 4/9))")

    lmin, lmax, lst = float(P["sweep.lam_min"]), float(P["sweep.lam_max"]), float(P["sweep.lam_step"])
    lams = [round(x, 6) for x in np.arange(lmin, lmax + lst * 1e-6, lst)] if lst > 0 else [lmin]
    designs = {}
    for lam in lams:
        d = design(lam, a, alpha, CL, CD, N, rd, dr, label=f"lambda_R = {fmt(lam)}")
        designs[d["label"]] = d
        tables[f"Q6 Blade table {d['label']}"] = design_table(d, R)
    res["designs"] = designs
    d1 = designs[next(iter(designs))]
    i = 0
    L.add("I.2", f"Example, element 1 of {d1['label']}: lambda_1", f"lambda_1 = {fmt(rd[i])} x {fmt(d1['lamR'])}",
          float(d1["lam"][i]))
    L.add("I.2", "    flow angle", f"beta_1 = atan({fmt(1 - a)} / {fmt(float(d1['lam'][i]))})", float(d1["beta"][i]), "deg")
    L.add("I.2", "    twist angle", f"beta_t,1 = {fmt(float(d1['beta'][i]))} - {fmt(alpha)}", float(d1["bt"][i]), "deg")
    L.add("I.2", "    chord", "c_1/R (Eq. 47)", float(d1["c"][i]),
          note=f"= {fmt(float(d1['c'][i]) * R)} m for R = {fmt(R)} m")
    for d in designs.values():
        L.add("I.2", f"{d['label']}: chord at root / mid / tip element",
              f"c/R = {fmt(float(d['c'][0]))} / {fmt(float(np.interp(0.5, rd, d['c'])))} / {fmt(float(d['c'][-1]))}",
              note=f"twist {fmt(float(d['bt'][0]))} ... {fmt(float(d['bt'][-1]))} deg")

    # Q8 / Q9
    L.head("I.2b", "Questions 8 and 9 - design TSR from a measured chord")
    small = designs[next(iter(designs))]
    L.text("I.2b", f"Q8: for {small['label']} the chord at the root element is c/R = {fmt(float(small['c'][0]))} "
           f"({fmt(float(small['c'][0]) * R)} m for R = {fmt(R)} m) and {fmt(float(small['c'][-1]))} at the tip; "
           f"the blades cover SB/SD = {fmt(small['SB'] * 100)} % of the rotor disk"
           + (" (more than 100 %: the blades would overlap, not realistic)." if small["SB"] > 1 else "."))
    res["match"] = {}
    for q, tag in (("q8", "Q8 slow turbine (Fig. 2)"), ("q9", "Q9 fast turbine (Fig. 1, V90)")):
        n_q = int(P[f"match.{q}_N"])
        rd_q = float(P[f"match.{q}_rd"])
        c_q = float(P[f"match.{q}_c"])
        lam_q = solve_lambda(c_q, rd_q, a, n_q, CL, CD)
        res["match"][q] = dict(N=n_q, rd=rd_q, c=c_q, lam=lam_q)
        if lam_q is None:
            L.add("I.2b", f"{tag}: no lambda_R gives c/R = {fmt(c_q)} at r/R = {fmt(rd_q)}", status="FAIL")
            continue
        L.add("I.2b", f"{tag}: lambda_R with c/R({fmt(rd_q)}) = {fmt(c_q)}, N = {n_q}",
              f"c(r_d = {fmt(rd_q)}, lambda_R) = {fmt(c_q)} (Eq. 47, solved by bisection)", lam_q, status="chosen",
              note=f"lambda_R = {fmt(lam_q)} lies in the usual range of: {_tsr_type(P, lam_q)} "
                   "(CPcures_WindTurbines.png)")

    # Q10
    L.head("I.2c", "Question 10 - Blade surface over rotor disk")
    L.add("I.2c", "Projected blade area over disk area",
          f"S_B/S_D = N/pi x sum(c_i/R x Delta(r_i/R) x cos(beta_t,i)), Delta(r/R) = {fmt(dr)}")
    for d in designs.values():
        L.add("I.2c", d["label"], "S_B/S_D", d["SB"] * 100, "%")
    if len(designs) >= 2:
        x = np.log([d["lamR"] for d in designs.values()])
        y = np.log([d["SB"] for d in designs.values()])
        k, b0 = np.polyfit(x, y, 1)
        res["sb_fit"] = (k, math.exp(b0))
        L.add("I.2c", "Log-log fit over the sweep", f"S_B/S_D = {fmt(math.exp(b0))} x lambda_R^{k:.3f}", k)
        dl = list(designs.values())
        k2 = math.log(dl[-1]["SB"] / dl[-2]["SB"]) / math.log(dl[-1]["lamR"] / dl[-2]["lamR"])
        L.add("I.2c", f"Local log-log slope between lambda_R = {fmt(dl[-2]['lamR'])} and {fmt(dl[-1]['lamR'])}",
              "slope = Delta ln(S_B) / Delta ln(lambda_R)", k2,
              note="at high lambda_R the chord varies as 1/lambda_R^2 (Eq. 47), so the slope tends to -2")
    tables["Q10-Q11 Summary over lambda_R"] = (
        ["lambda_R", "c/R root", "c/R tip", "beta_t root (deg)", "beta_t tip (deg)", "S_B/S_D (%)", "CT", "CM", "CP"],
        [[d["lamR"], float(d["c"][0]), float(d["c"][-1]), float(d["bt"][0]), float(d["bt"][-1]), d["SB"] * 100,
          d["CT"], d["CM"], d["CP"]] for d in designs.values()])

    # ============================================================ Q I.3
    L.head("I.3", "Question I.3 - CT, CM and CP as functions of lambda_R")
    L.add("I.3", "Torque coefficient (Eq. 51)",
          "CM = N/pi x Delta(r/R) x sum(((1 - a)^2 + lambda_i^2) c_i/R r_i/R (CL sin(beta_i) - CD cos(beta_i)))")
    L.add("I.3", "Thrust coefficient (Eq. 54)",
          "CT = N/pi x Delta(r/R) x sum(((1 - a)^2 + lambda_i^2) c_i/R (CL cos(beta_i) + CD sin(beta_i)))")
    L.add("I.3", "Power coefficient (Eq. 55)", "CP = CM x lambda_R")
    ct_ideal = 4 * a * (1 - a) * (1 - r0 ** 2)
    L.add("I.3", "Check: momentum thrust on the annulus r_start ... R",
          f"CT = 4a(1 - a)(1 - r_start^2) = 4 x {fmt(a)} x {fmt(1 - a)} x (1 - {fmt(r0)}^2)", ct_ideal,
          note="the chord comes from this momentum balance, so the blade-element CT must give the same value")
    for d in designs.values():
        L.add("I.3", d["label"], f"CT = {fmt(d['CT'])}, CM = {fmt(d['CM'])}, CP = {fmt(d['CM'])} x {fmt(d['lamR'])}",
              d["CP"], status="OK" if abs(d["CT"] - ct_ideal) < 1e-3 * max(ct_ideal, 1e-9) else "check")
    cp_betz = 16 / 27
    cp_ideal_a = 4 * a * (1 - a) ** 2 * (1 - r0 ** 2)
    L.add("I.3", "Ideal CP without drag (actuator disk on the same annulus)",
          f"CP = 4a(1 - a)^2 (1 - r_start^2)", cp_ideal_a, note=f"Betz limit 16/27 = {fmt(cp_betz)}; the gap "
          "to the blade CP is the drag loss (CD/CL), which grows with lambda_R")

    fmin, fmax, fst = float(P["sweep.fine_min"]), float(P["sweep.fine_max"]), float(P["sweep.fine_step"])
    fl = np.arange(fmin, fmax + fst * 1e-6, fst) if fst > 0 else np.array([fmin])
    fine = [design(x, a, alpha, CL, CD, N, rd, dr) for x in fl]
    res["fine"] = dict(lam=fl, CT=np.array([d["CT"] for d in fine]), CM=np.array([d["CM"] for d in fine]),
                       CP=np.array([d["CP"] for d in fine]), SB=np.array([d["SB"] for d in fine]))
    k = int(np.argmax(res["fine"]["CP"]))
    L.add("I.3", "Highest CP over the smooth sweep", f"CP max at lambda_R = {fmt(fl[k])}", float(res["fine"]["CP"][k]),
          note="with this model (no tip loss, constant alpha) CP falls when lambda_R grows: the drag term "
               "CD cos(beta) weighs more when the flow angle beta is small")
    # drag influence: same sweep with CD = 0 and with other L/D
    res["fine"]["CP_nodrag"] = np.array([design(x, a, alpha, CL, 0.0, N, rd, dr)["CP"] for x in fl])
    ldr_set = [20, 40, best[3]] if best[3] > 40 else [10, 20, best[3]]
    res["fine"]["ldr"] = {}
    for q in ldr_set:
        res["fine"]["ldr"][q] = np.array([design(x, a, alpha, CL, CL / q, N, rd, dr)["CP"] for x in fl])
    L.add("I.3", "Lift-to-drag ratio effect: chart 'CP vs lambda_R and L/D'",
          note="CP(lambda_R) recalculated with CL/CD = " + "; ".join(fmt(q) for q in ldr_set) + " and with CD = 0")

    # ============================================================ Q12
    lam7 = float(P["case.lam"])
    L.head("Q12", f"Question 12 - Case study lambda_R = {fmt(lam7)}")
    base = design(lam7, a, alpha, CL, CD, N, rd, dr, label=f"alpha = {fmt(alpha)} deg, a = {fmt(a)}")
    alpha_b, how_b = _alpha_from(P["case.alpha_b"], best, st)
    CLb, CDb = coeffs(al, cl, cd, alpha_b)
    da = design(lam7, a, alpha_b, CLb, CDb, N, rd, dr, label=f"alpha = {fmt(alpha_b)} deg ({how_b}), a = {fmt(a)}")
    ab = float(P["case.a_b"])
    db = design(lam7, ab, alpha, CL, CD, N, rd, dr, label=f"alpha = {fmt(alpha)} deg, a = {fmt(ab)}")
    res["q12"] = dict(base=base, alpha=da, a=db)
    L.add("Q12", f"12a: CL and CD at alpha = {fmt(alpha_b)} deg ({how_b})", f"CL = {fmt(CLb)}, CD = {fmt(CDb)}, CL/CD",
          CLb / CDb)
    comp = []
    for d in (base, da, db):
        comp.append([d["label"], d["CL"] / d["CD"] if d["CD"] else float("inf"), float(d["c"][0]),
                     float(d["c"][-1]), d["SB"] * 100, d["CT"], d["CM"], d["CP"]])
        L.add("Q12", d["label"], f"CT = {fmt(d['CT'])}, CM = {fmt(d['CM'])}, CP", d["CP"],
              note=f"c/R root {fmt(float(d['c'][0]))}, tip {fmt(float(d['c'][-1]))}, S_B/S_D {fmt(d['SB'] * 100)} %")
    L.add("Q12", "12a: chord ratio stall / best L/D (mean over elements)", "mean(c_stall / c_opt)",
          float(np.mean(da["c"] / base["c"])), note="higher CL at stall -> shorter chord for the same thrust; "
          "the lower L/D costs CP")
    L.add("Q12", "12b: CT with a = " + fmt(ab), f"momentum: 4a(1 - a)(1 - r_start^2) = 4 x {fmt(ab)} x {fmt(1 - ab)} x "
          f"(1 - {fmt(r0)}^2)", 4 * ab * (1 - ab) * (1 - r0 ** 2),
          note="lower induction -> less thrust and less power, smaller chord")
    tables[f"Q12 Comparison lambda_R = {fmt(lam7)}"] = (
        ["case", "CL/CD", "c/R root", "c/R tip", "S_B/S_D (%)", "CT", "CM", "CP"], comp)
    for tag, d in (("design", base), ("12a", da), ("12b", db)):
        tables[f"Q12 Blade table {tag}: {d['label']}"] = design_table(d, R)

    # ============================================================ power
    L.head("PW", "V90 power curve with the designed rotor (ideal control, Fig. 22 of the notes)")
    lop = float(P["power.lam_op"])
    dp = design(lop, a, alpha, CL, CD, N, rd, dr)
    rho, nu = float(P["power.rho"]), float(P["power.nu"])
    Pn = float(P["power.Pn"]) * 1e3
    A = math.pi * R ** 2
    L.add("PW", "Swept area", f"A = pi R^2 = pi x {fmt(R)}^2", A, "m2")
    L.add("PW", f"CP of the design lambda_R = {fmt(lop)}", "CP", dp["CP"])
    vr = (Pn / (0.5 * rho * A * dp["CP"])) ** (1 / 3) if dp["CP"] > 0 else float("nan")
    L.add("PW", "Rated wind speed", f"v_r = (P_n / (0.5 rho A CP))^(1/3) = ({Pn:.0f} / (0.5 x {fmt(rho)} x "
          f"{fmt(A)} x {fmt(dp['CP'])}))^(1/3)", vr, "m/s")
    om = lop * vr / R
    L.add("PW", "Rotor speed at rated wind", f"omega = lambda_R v_r / R = {fmt(lop)} x {fmt(vr)} / {fmt(R)}",
          om * 60 / (2 * math.pi), "rpm", note=f"omega = {fmt(om)} rad/s, tip speed {fmt(om * R)} m/s")
    Fx = dp["CT"] * 0.5 * rho * A * vr ** 2
    L.add("PW", "Rotor thrust at rated wind", f"F_x = CT x 0.5 rho A v_r^2", Fx / 1e3, "kN")
    i5 = int(np.argmin(abs(rd - 0.5)))
    W = vr * math.sqrt(dp["w2"][i5])
    c5 = float(dp["c"][i5]) * R
    Re5 = W * c5 / nu
    L.add("PW", f"Reynolds number at r/R = {fmt(rd[i5])} at rated wind",
          f"Re = W c / nu = {fmt(W)} x {fmt(c5)} / ({nu * 1e6:g} x 10^-6)", Re5,
          note=f"polar used: Re = {P['design.re']}")
    v = np.arange(0, float(P["power.v_out"]) + 2.0001, 0.25)
    pw = np.where((v >= float(P["power.v_in"])) & (v <= float(P["power.v_out"])),
                  np.minimum(Pn, 0.5 * rho * A * dp["CP"] * v ** 3), 0.0)
    res["power"] = dict(v=v, P=pw / 1e3, vr=vr, lam=lop, CP=dp["CP"])
    tables["Power curve"] = (["v (m/s)", "P (kW)", "CP used"],
                             [[float(x), float(p) / 1e3, dp["CP"] if p > 0 and p < Pn else
                               (Pn / (0.5 * rho * A * x ** 3) if p > 0 else 0.0)] for x, p in zip(v, pw)])

    res["marks"] = best_marks(res)
    res["seconds"] = time.time() - t0
    res["n_checks"] = sum(1 for s in L.steps if s.get("status") in ("OK", "check", "FAIL"))
    res["fails"] = [s for s in L.steps if s.get("status") in ("check", "FAIL")]
    return res


# ------------------------------------------------------------------ best values
def _col(cols, name):
    return cols.index(name) if name in cols else None


def _star(rows, j, how):
    """Row indices with the best value of column j (max or min)."""
    vals = [(i, float(r[j])) for i, r in enumerate(rows)
            if j is not None and isinstance(r[j], (int, float)) and np.isfinite(r[j])]
    if len(vals) < 2 or len({v for _i, v in vals}) < 2:
        return []
    b = (max if how == "max" else min)(v for _i, v in vals)
    return [i for i, v in vals if v == b]


def best_marks(res):
    """{table: {"rows": {i: "best" | "stall"}, "cells": {(i, j)}}} - what the UI highlights.
    Rows: green = best choice, amber = stall. Cells: star on the best value of a column."""
    out = {}
    tb = res["tables"]
    a_best, a_stall = res["best"][0], res["stall"][0]

    name = "Airfoil polar (chosen Re)"
    cols, rows = tb[name]
    m = dict(rows={}, cells=set())
    for i, r in enumerate(rows):
        if abs(r[0] - a_best) < 1e-9:
            m["rows"][i] = "best"
            m["cells"].add((i, 3))
        elif abs(r[0] - a_stall) < 1e-9:
            m["rows"][i] = "stall"
            m["cells"].add((i, 1))
    out[name] = m

    name = "Q4 Stall and best L/D"
    out[name] = dict(rows={0: "stall", 1: "best"}, cells={(0, 2), (1, 4)})

    name = "Q10-Q11 Summary over lambda_R"
    cols, rows = tb[name]
    cells = {(i, _col(cols, "CP")) for i in _star(rows, _col(cols, "CP"), "max")}
    cells |= {(i, _col(cols, "S_B/S_D (%)")) for i in _star(rows, _col(cols, "S_B/S_D (%)"), "min")}
    out[name] = dict(rows={}, cells=cells)

    for name, (cols, rows) in tb.items():
        if name.startswith("Q12 Comparison"):
            jcp = _col(cols, "CP")
            best_rows = _star(rows, jcp, "max")
            cells = {(i, jcp) for i in best_rows}
            cells |= {(i, _col(cols, "CL/CD")) for i in _star(rows, _col(cols, "CL/CD"), "max")}
            cells |= {(i, _col(cols, "S_B/S_D (%)")) for i in _star(rows, _col(cols, "S_B/S_D (%)"), "min")}
            out[name] = dict(rows={i: "best" for i in best_rows}, cells=cells)

    # reference rotor types that match the lambda_R found in Q8 / Q9
    hits = {}
    for q in ("q8", "q9"):
        lam = res["match"][q]["lam"]
        if lam:
            for i, r in enumerate(res["params"].tables["TSR"]["rows"]):
                if float(r[2]) <= lam <= float(r[3]):
                    hits[i] = "best"
    out["TSR"] = dict(rows=hits, cells=set())
    return out
