"""Annual energy yield of a variable speed wind turbine at two sites (BE2_Energy_Yield_SGB.pdf).

II.1 wind potential, II.2 rated speed v_n -> E, E_adim, LF, P_n, II.3 larger rotor at the
same P_n (rotor-1) and rotor drag F_x, II.4 S-shape power curve (rotor-2).
Every result goes to the calculation log with its formula."""
import math
import time

import numpy as np

from ..core.calc import Log, fmt

SITES = [("off", "North Sea", "wind_off"), ("on", "Dakhla", "wind_on")]


# ------------------------------------------------------------------ helpers
def wind(P, key):
    rows = sorted(P.tables[key]["rows"], key=lambda r: float(r[0]))
    return np.array([float(r[0]) for r in rows]), np.array([float(r[1]) for r in rows])


def cp_max(P):
    rows = sorted(P.tables["cp"]["rows"], key=lambda r: float(r[0]))
    lam = np.array([float(r[0]) for r in rows])
    cp = np.array([float(r[1]) for r in rows])
    i = int(np.argmax(cp))
    mode = str(P["rotor.cp_mode"]).strip().lower()
    if mode.startswith("fit") and 0 < i < len(lam) - 1:
        a, b, c = np.polyfit(lam[i - 1:i + 2], cp[i - 1:i + 2], 2)
        lo = -b / (2 * a)
        return float(np.polyval([a, b, c], lo)), float(lo), lam, cp, "parabola through the 3 best points"
    return float(cp[i]), float(lam[i]), lam, cp, "best table point"


def power_curve(v, S, cp, pn, rho, v_in, v_out):
    """Electrical power (W): 0.5 rho S v^3 CPmax up to P_n, P_n above, 0 outside cut-in ... cut-out."""
    p = np.minimum(0.5 * rho * S * v ** 3 * cp, pn)
    return np.where((v >= v_in) & (v <= v_out), p, 0.0)


def energy(v, h, p):
    return float(np.sum(p * h))           # Wh / year


def ct_iter(cp_rot, n):
    """Eq. (1): CT_i = 2 CP / (1 + sqrt(1 - CT_(i-1))), CT_0 = CP. Returns the list of iterates and a flag."""
    out = [cp_rot]
    ok = True
    for _ in range(n):
        x = 1 - out[-1]
        if x < 0:
            ok = False
            x = 0.0
        out.append(2 * cp_rot / (1 + math.sqrt(x)))
    return out, ok


def drag_table(v, p, S, rho, eta, n):
    cols = ["v1 (m/s)", "P (MW)", "CP elec", "CP rotor", "CT initial"] + [f"CT iter {k}" for k in range(1, n + 1)] \
        + ["F_x (N)"]
    rows, fx, ok_all = [], [], True
    for vi, pi in zip(v, p):
        cpe = pi / (0.5 * rho * S * vi ** 3) if vi > 0 else 0.0
        cpr = cpe / eta
        its, ok = ct_iter(cpr, n)
        ok_all &= ok
        f = its[-1] * 0.5 * rho * S * vi ** 2
        fx.append(f)
        rows.append([float(vi), pi / 1e6, cpe, cpr] + its + [f])
    return cols, rows, np.array(fx), ok_all


def _num(x):
    try:
        return float(str(x).replace(",", "."))
    except ValueError:
        return None


# ------------------------------------------------------------------ run
def run(P):
    t0 = time.time()
    L = Log()
    tables = {}
    res = dict(params=P, log=L, tables=tables, time=time.strftime("%H:%M:%S"), marks={})
    rho = float(P["site.rho"])
    H = float(P["site.hours"])
    D = float(P["rotor.D"])
    v_in, v_out = float(P["rotor.v_in"]), float(P["rotor.v_out"])
    eta = float(P["rotor.eta"])
    S = math.pi * D ** 2 / 4
    sites = {}
    for k, name, tkey in SITES:
        v, h = wind(P, tkey)
        sites[k] = dict(name=name, v=v, h=h)
    res["sites"] = sites

    # ============================================================ II.1
    L.head("II.1", "Question II.1 - Wind potential of the two sites")
    L.add("II.1", "Wind energy per unit area in one speed bin (Q2)", "e(v1) = 0.5 rho v1^3 N_h / 1000",
          unit="kWh/m2/year", note=f"rho = {fmt(rho)} kg/m3, N_h = hours per year at speed v1")
    for k, s in sites.items():
        v, h = s["v"], s["h"]
        e = 0.5 * rho * v ** 3 * h / 1000
        s["e"], s["ecum"] = e, np.cumsum(e)
        s["vmean"] = float(np.sum(v * h) / np.sum(h))
        s["v_freq"] = float(v[int(np.argmax(h))])
        s["v_en"] = float(v[int(np.argmax(e))])
        s["etot"] = float(e.sum())
        s["e_above"] = float(e[v > v_out].sum())
        s["e_below"] = float(e[v < v_in].sum())
        n = s["name"]
        L.add("II.1", f"{n}: hours in the file", "sum(N_h)", float(h.sum()), "h",
              status="OK" if abs(h.sum() - H) <= 0.01 * H else "check",
              note=f"a year has {fmt(H)} h")
        L.add("II.1", f"{n}: mean wind speed", "v_mean = sum(v1 N_h) / sum(N_h)", s["vmean"], "m/s")
        L.add("II.1", f"{n}: most frequent speed / most energetic speed", f"argmax N_h = {fmt(s['v_freq'])} m/s, "
              f"argmax e", s["v_en"], "m/s",
              note="the energy grows with v1^3, so the most energetic speed is above the most frequent one")
        L.add("II.1", f"{n}: total wind energy per unit area", "E_wind/S = sum(e)", s["etot"], "kWh/m2/year")
        if s["e_above"] > 0:
            L.add("II.1", f"{n}: energy above cut-out ({fmt(v_out)} m/s), lost by the turbine",
                  f"sum(e, v1 > {fmt(v_out)}) / sum(e) x 100", s["e_above"] / s["etot"] * 100, "%")
        L.add("II.1", f"{n}: energy below cut-in ({fmt(v_in)} m/s)", f"sum(e, v1 < {fmt(v_in)}) / sum(e) x 100",
              s["e_below"] / s["etot"] * 100, "%")
        tables[f"Q1-Q3 Wind and energy, {n}"] = (
            ["v1 (m/s)", "N_h (h/year)", "e (kWh/m2/year)", "cumulated e (kWh/m2/year)", "cumulated e (%)"],
            [[float(a), float(b), float(c), float(d), float(d) / s["etot"] * 100]
             for a, b, c, d in zip(v, h, s["e"], s["ecum"])])
        res["marks"][f"Q1-Q3 Wind and energy, {n}"] = dict(
            rows={int(np.argmax(h)): "stall", int(np.argmax(s["e"])): "best"}, cells=set())
    so, sn = sites["off"], sites["on"]
    L.text("II.1", f"North Sea: strong winds over a wide range (mean {fmt(so['vmean'])} m/s, "
           f"{fmt(so['etot'])} kWh/m2/year, {fmt(so['etot'] / sn['etot'], 3)} x Dakhla). Interest: a lot of energy. "
           f"Drawback: the energy is spread up to {fmt(so['v'].max())} m/s, so a turbine rated at a moderate speed "
           f"cuts a large part of it ({fmt(so['e_above'] / so['etot'] * 100, 3)} % is even above cut-out), and the "
           "structure must stand strong winds and loads.")

    # ============================================================ II.2
    L.head("II.2", "Question II.2 - Rated speed v_n, energy and load factor (D = %s m)" % fmt(D))
    cpm, lam_opt, lam_t, cp_t, how = cp_max(P)
    res["cp"] = dict(lam=lam_t, cp=cp_t, cpmax=cpm, lam_opt=lam_opt)
    L.add("II.2", "Q4 Maximum power coefficient (electrical)", f"CP_max = max CP(lambda_R) ({how})", cpm,
          status="chosen", note=f"at lambda_R = {fmt(lam_opt)}; the variable speed rotor keeps this lambda_R "
                                "below v_n")
    L.add("II.2", "Swept area", f"S = pi D^2 / 4 = pi x {fmt(D)}^2 / 4", S, "m2")
    L.add("II.2", "Power below v_n", "P = 0.5 rho S v1^3 CP_max")
    L.add("II.2", "Nominal power for a rated speed v_n", "P_n = 0.5 rho S v_n^3 CP_max")
    L.add("II.2", "Hours at nominal power (Q7)", "h_Pn(v_n) = sum(N_h, v_n <= v1 <= v_cut-out)")
    L.add("II.2", "Energy (Q7)", "E = sum(0.5 rho S v1^3 CP_max N_h, v_cut-in <= v1 < v_n) + P_n h_Pn")
    L.add("II.2", "Normalised energy and load factor", f"E_adim = E / E(v_n = {fmt(v_out)}),  "
          f"LF = E / (P_n x {fmt(H)})")
    vns = np.arange(v_in, v_out + 1e-9, 1.0)
    res["sweep"] = {}
    for k, s in sites.items():
        v, h = s["v"], s["h"]
        rows = []
        emax = None
        out = dict(vn=vns, Pn=[], E=[], hPn=[], LF=[], Eadim=[])
        for vn in vns:
            pn = 0.5 * rho * S * vn ** 3 * cpm
            p = power_curve(v, S, cpm, pn, rho, v_in, v_out)
            E = energy(v, h, p)
            hpn = float(h[(v >= vn) & (v <= v_out)].sum())
            out["Pn"].append(pn)
            out["E"].append(E)
            out["hPn"].append(hpn)
            out["LF"].append(E / (pn * H))
        emax = out["E"][-1]
        out["Eadim"] = [e / emax for e in out["E"]]
        for key in ("Pn", "E", "hPn", "LF", "Eadim"):
            out[key] = np.array(out[key])
        res["sweep"][k] = out
        for i, vn in enumerate(vns):
            rows.append([float(vn), out["Pn"][i] / 1e6, out["hPn"][i], out["E"][i] / 1e9, out["Eadim"][i],
                         out["LF"][i] * 100, lam_opt * vn / (D / 2) * 60 / (2 * math.pi)])
        tables[f"Q7 E, E_adim, LF, P_n vs v_n, {s['name']}"] = (
            ["v_n (m/s)", "P_n (MW)", "h_Pn (h)", "E (GWh/year)", "E_adim", "LF (%)", "Omega (rpm)"], rows)
        L.add("II.2", f"{s['name']}: E_max = E(v_n = {fmt(v_out)} m/s)", "E_max", emax / 1e9, "GWh/year",
              note=f"P_n = {fmt(out['Pn'][-1] / 1e6)} MW, LF = {fmt(out['LF'][-1] * 100)} %")
    L.text("II.2", "Q6: a higher v_n means a bigger generator (P_n ~ v_n^3): E rises but less and less (the extra "
           "power is only produced during the few hours of strong wind) while LF falls, because P_n x 8760 grows "
           "faster than E. A lower v_n gives a small, well used generator (high LF) but wastes the strong winds.")

    # ---- Q8 choice
    L.head("Q8", "Questions 8 and 9 - Choice of v_n and summary")
    pn_max = float(P["choice.pn_max"]) * 1e6
    res["choice"] = {}
    q9 = []
    for k, s in sites.items():
        sw = res["sweep"][k]
        target = float(P[f"choice.lf_{k}"])
        ok = (sw["LF"] >= target - 1e-12) & (sw["Pn"] <= pn_max + 1e-6)
        user = _num(P[f"choice.vn_{k}"])
        if user is not None:
            i = int(np.argmin(abs(sw["vn"] - user)))
            how_c = "user value"
        elif ok.any():
            i = int(np.flatnonzero(ok)[np.argmax(sw["E"][ok])])
            how_c = f"highest E with LF >= {fmt(target * 100)} % and P_n <= {fmt(pn_max / 1e6)} MW"
        else:
            i = int(np.argmax(sw["LF"]))
            how_c = "no v_n reaches the target LF: highest LF taken"
        vn = float(sw["vn"][i])
        om = lam_opt * vn / (D / 2) * 60 / (2 * math.pi)
        ch = dict(i=i, vn=vn, Pn=float(sw["Pn"][i]), E=float(sw["E"][i]), LF=float(sw["LF"][i]),
                  Eadim=float(sw["Eadim"][i]), omega=om, target=target)
        res["choice"][k] = ch
        L.add("Q8", f"{s['name']}: chosen v_n ({how_c})", "v_n", vn, "m/s", status="chosen",
              note=f"P_n = {fmt(ch['Pn'] / 1e6)} MW, E = {fmt(ch['E'] / 1e9)} GWh/year, "
                   f"E_adim = {fmt(ch['Eadim'])}, LF = {fmt(ch['LF'] * 100)} %")
        if i + 1 < len(sw["vn"]):
            L.add("Q8", f"    next v_n = {fmt(sw['vn'][i + 1])} m/s would give",
                  f"E = {fmt(sw['E'][i + 1] / 1e9)} GWh/year (+{fmt((sw['E'][i + 1] / ch['E'] - 1) * 100)} %), LF",
                  sw["LF"][i + 1] * 100, "%")
        L.add("Q8", f"{s['name']}: Q9 rotor speed at v_n",
              f"Omega = lambda_opt v_n / R x 60 / (2 pi) = {fmt(lam_opt)} x {fmt(vn)} / {fmt(D / 2)} x 60 / (2 pi)",
              om, "rpm")
        q9.append([s["name"], vn, ch["Pn"] / 1e6, ch["Eadim"], ch["E"] / 1e9, ch["LF"] * 100, om])
        name = f"Q7 E, E_adim, LF, P_n vs v_n, {s['name']}"
        res["marks"][name] = dict(rows={i: "best"}, cells=set())
    tables["Q9 Summary of the chosen v_n"] = (["Site", "v_n (m/s)", "P_n (MW)", "E_adim", "E (GWh)", "LF (%)",
                                               "Omega (rpm)"], q9)
    res["marks"]["Q9 Summary of the chosen v_n"] = dict(rows={0: "best", 1: "best"}, cells=set())

    # ============================================================ II.3
    L.head("II.3", "Question II.3 - Larger rotor at the same P_n (North Sea)")
    off = res["choice"]["off"]
    pn = off["Pn"]
    v, h = sites["off"]["v"], sites["off"]["h"]
    dmax = float(P["rotor1.d_max"])
    L.add("II.3", "Rotor-1 diameter for a lower v_n' at the same P_n",
          "D' = sqrt(8 P_n / (rho pi CP_max v_n'^3))", note=f"P_n = {fmt(pn / 1e6)} MW kept from rotor-0")
    cand = []
    for vn1 in np.arange(max(v_in, 1.0), off["vn"] + 1e-9, 1.0):
        d1 = math.sqrt(8 * pn / (rho * math.pi * cpm * vn1 ** 3))
        cand.append((float(vn1), d1))
    user = _num(P["rotor1.vn1"])
    if user is not None:
        vn1 = float(user)
        how1 = "user value"
    else:
        fit = [c for c in cand if c[1] <= dmax + 1e-9]
        vn1 = min(fit)[0] if fit else off["vn"]
        how1 = f"smallest integer v_n' with D' <= {fmt(dmax)} m"
    d1 = math.sqrt(8 * pn / (rho * math.pi * cpm * vn1 ** 3))
    S1 = math.pi * d1 ** 2 / 4
    p0 = power_curve(v, S, cpm, pn, rho, v_in, v_out)
    p1 = power_curve(v, S1, cpm, pn, rho, v_in, v_out)
    E0, E1 = energy(v, h, p0), energy(v, h, p1)
    LF0, LF1 = E0 / (pn * H), E1 / (pn * H)
    res["rotor1"] = dict(vn=vn1, D=d1, S=S1, E=E1, LF=LF1, E0=E0, LF0=LF0, Pn=pn, vn0=off["vn"])
    tables["Q11 Rotor-1 candidates (same P_n)"] = (["v_n' (m/s)", "D' (m)", "D'/D", "fits D' max"],
                                                   [[a, b, b / D, "yes" if b <= dmax + 1e-9 else "no"]
                                                    for a, b in cand])
    res["marks"]["Q11 Rotor-1 candidates (same P_n)"] = dict(
        rows={i: "best" for i, c in enumerate(cand) if abs(c[0] - vn1) < 1e-9}, cells=set())
    L.add("II.3", f"Chosen v_n' ({how1})", "v_n'", vn1, "m/s", status="chosen")
    L.add("II.3", "Rotor-1 diameter", f"D' = sqrt(8 x {fmt(pn)} / ({fmt(rho)} x pi x {fmt(cpm)} x {fmt(vn1)}^3))",
          d1, "m", status="OK" if d1 <= dmax + 1e-9 else "check", note=f"D' max = {fmt(dmax)} m, D'/D = {fmt(d1 / D)}")
    L.add("II.3", "Rotor-0 energy and load factor", f"E = {fmt(E0 / 1e9)} GWh/year, LF", LF0 * 100, "%")
    L.add("II.3", "Rotor-1 energy", "E' = sum(P'(v1) N_h)", E1 / 1e9, "GWh/year",
          note=f"+{fmt((E1 / E0 - 1) * 100)} % compared with rotor-0")
    L.add("II.3", "Rotor-1 load factor", f"LF' = E' / (P_n x {fmt(H)})", LF1 * 100, "%",
          note=f"+{fmt((LF1 / LF0 - 1) * 100)} % (relative), +{fmt((LF1 - LF0) * 100)} points")
    tables["Q11 Rotor-0 / rotor-1"] = (["rotor", "D (m)", "v_n (m/s)", "P_n (MW)", "E (GWh/year)", "LF (%)",
                                        "Omega at v_n (rpm)"],
                                       [["rotor-0", D, off["vn"], pn / 1e6, E0 / 1e9, LF0 * 100,
                                         lam_opt * off["vn"] / (D / 2) * 30 / math.pi],
                                        ["rotor-1", d1, vn1, pn / 1e6, E1 / 1e9, LF1 * 100,
                                         lam_opt * vn1 / (d1 / 2) * 30 / math.pi],
                                        ["increase (%)", (d1 / D - 1) * 100, "", 0.0, (E1 / E0 - 1) * 100,
                                         (LF1 / LF0 - 1) * 100, ""]])
    res["marks"]["Q11 Rotor-0 / rotor-1"] = dict(rows={1: "best"}, cells=set())

    # ---- Q12 drag
    L.head("Q12", "Question 12 - Rotor drag F_x(v1), rotor-0 and rotor-1")
    n_it = int(P["drag.n_iter"])
    L.add("Q12", "Aerodynamic power coefficient", f"CP_rotor = CP_elec / eta = (P / (0.5 rho S v1^3)) / {fmt(eta)}")
    L.add("Q12", "Thrust coefficient (Betz, iterated)", "CT_i = 2 CP_rotor / (1 + sqrt(1 - CT_(i-1))),  CT_0 = CP_rotor",
          note=f"{n_it} iterations")
    L.add("Q12", "Rotor drag", "F_x = CT x 0.5 rho S v1^2")
    vg = np.arange(v_in, v_out + 1e-9, 1.0)
    pg0 = power_curve(vg, S, cpm, pn, rho, v_in, v_out)
    pg1 = power_curve(vg, S1, cpm, pn, rho, v_in, v_out)
    c0, r0, fx0, ok0 = drag_table(vg, pg0, S, rho, eta, n_it)
    c1, r1, fx1, ok1 = drag_table(vg, pg1, S1, rho, eta, n_it)
    tables["Q12 Drag table rotor-0"] = (c0, r0)
    tables["Q12 Drag table rotor-1"] = (c1, r1)
    for nm, fx in (("Q12 Drag table rotor-0", fx0), ("Q12 Drag table rotor-1", fx1)):
        res["marks"][nm] = dict(rows={int(np.argmax(fx)): "stall"}, cells={(int(np.argmax(fx)), len(c0) - 1)})
    cpr = cpm / eta
    its, _ok = ct_iter(cpr, n_it)
    L.add("Q12", "Below v_n: CP_rotor and converged CT", f"CP_rotor = {fmt(cpm)} / {fmt(eta)} = {fmt(cpr)}, CT",
          its[-1], status="OK" if cpr <= 16 / 27 and ok0 and ok1 else "FAIL",
          note=f"exact solution CT = 4a(1 - a) with a from CP = 4a(1 - a)^2; Betz limit 16/27 = {fmt(16 / 27)}")
    L.add("Q12", "Rotor-0 maximum drag", f"F_x,max at v1 = {fmt(vg[int(np.argmax(fx0))])} m/s", fx0.max() / 1e3, "kN")
    L.add("Q12", "Rotor-1 maximum drag", f"F_x,max at v1 = {fmt(vg[int(np.argmax(fx1))])} m/s", fx1.max() / 1e3, "kN",
          note=f"{fmt(fx1.max() / fx0.max())} x rotor-0: the larger disk takes more thrust, maximum at v_n where "
               "CT is highest; above v_n the pitch control lowers CT")
    res["drag"] = dict(v=vg, fx0=fx0, fx1=fx1, p0=pg0, p1=pg1)

    # ============================================================ II.4
    L.head("II.4", "Question II.4 - S-shape power curve (rotor-2)")
    half = float(P["scurve.half"])
    scale = float(P["scurve.scale"])
    coef_rows = sorted(P.tables["s_coef"]["rows"], key=lambda r: float(r[0]))
    xk = np.array([float(r[0]) for r in coef_rows]) / 6.0
    ck = np.array([float(r[1]) for r in coef_rows])
    vmin = vn1 - half
    pmin = float(power_curve(np.array([vmin]), S1, cpm, pn, rho, v_in, v_out)[0])

    def p_s(vv, sc):
        vv = np.asarray(vv, dtype=float)
        p1v = power_curve(vv, S1, cpm, pn, rho, v_in, v_out)
        vk = vmin + xk * 2 * half
        p2k = power_curve(vk, S1, cpm, pn, rho, v_in, v_out) - sc * ck * (pn - pmin)
        inside = (vv >= vk[0]) & (vv <= vk[-1])
        return np.where(inside, np.interp(vv, vk, p2k), p1v), vk, p2k

    L.add("II.4", "S range", f"v_min = v_n' - {fmt(half)} = {fmt(vmin)} m/s ... v_n' + {fmt(half)} = "
          f"{fmt(vn1 + half)} m/s;  P_min = P_rotor-1(v_min)", pmin / 1e6, "MW")
    L.add("II.4", "Rotor-2 power in the S range (Table 4, line 5)",
          f"P = P_rotor-1 - k x coef x (P_n - P_min), k = {fmt(scale)}",
          note="linear between the 7 points of Table 4; rotor-1 curve outside the S range")
    _p, vk, p2k = p_s(np.array([vmin]), scale)
    p1k = power_curve(vk, S1, cpm, pn, rho, v_in, v_out)
    tables["Q13 Table 4 S-curve"] = (["(v - v_min)/6", "P_rotor-1 (MW)", "(P_rotor-1 - P)/(P_n - P_min)", "v (m/s)",
                                      "P rotor-2 (MW)"],
                                     [[f"{int(round(x * 6))}/6", a / 1e6, scale * c, b, d / 1e6]
                                      for x, a, c, b, d in zip(xk, p1k, ck, vk, p2k)])
    pg2, _vk, _p2k = p_s(vg, scale)
    c2, r2, fx2, ok2 = drag_table(vg, pg2, S1, rho, eta, n_it)
    tables["Q14 Drag table rotor-2"] = (c2, r2)
    res["marks"]["Q14 Drag table rotor-2"] = dict(rows={int(np.argmax(fx2)): "stall"},
                                                  cells={(int(np.argmax(fx2)), len(c2) - 1)})
    p2 = p_s(v, scale)[0]
    E2 = energy(v, h, p2)
    LF2 = E2 / (pn * H)
    res["drag"].update(fx2=fx2, p2=pg2)
    res["rotor2"] = dict(E=E2, LF=LF2, vk=vk, p2k=p2k, vmin=vmin, pmin=pmin, scale=scale,
                         vfine=np.linspace(v_in, v_out, 400))
    res["rotor2"]["pfine2"] = p_s(res["rotor2"]["vfine"], scale)[0]
    res["rotor2"]["pfine1"] = power_curve(res["rotor2"]["vfine"], S1, cpm, pn, rho, v_in, v_out)
    res["rotor2"]["pfine0"] = power_curve(res["rotor2"]["vfine"], S, cpm, pn, rho, v_in, v_out)
    L.add("II.4", "Rotor-2 energy", "E_2 = sum(P_2(v1) N_h)", E2 / 1e9, "GWh/year",
          note=f"{fmt((E2 / E1 - 1) * 100)} % compared with rotor-1")
    L.add("II.4", "Rotor-2 maximum drag", f"F_x,max at v1 = {fmt(vg[int(np.argmax(fx2))])} m/s", fx2.max() / 1e3,
          "kN", note=f"{fmt((fx2.max() / fx1.max() - 1) * 100)} % compared with rotor-1",
          status="OK" if ok2 else "FAIL")
    t5 = [["Rotor-1", E1 / 1e9, LF1 * 100, fx1.max() / 1e3], ["Rotor-2", E2 / 1e9, LF2 * 100, fx2.max() / 1e3],
          ["Difference (%)", (E2 / E1 - 1) * 100, (LF2 / LF1 - 1) * 100, (fx2.max() / fx1.max() - 1) * 100]]
    tables["Q15 Table 5 rotor-1 / rotor-2"] = (["", "E (GWh/year)", "LF (%)", "F_x,max (kN)"], t5)
    res["marks"]["Q15 Table 5 rotor-1 / rotor-2"] = dict(rows={}, cells={(0, 1), (0, 2), (1, 3)})

    # sensitivity on the scale of the coefficients (Q14: lower F_x max without losing too much energy)
    max_loss = float(P["scurve.max_loss"])
    sens = []
    for sc in np.round(np.arange(0, 3.0001, 0.25), 2):
        pp = p_s(v, sc)[0]
        e = energy(v, h, pp)
        _c, _r, fx, okk = drag_table(vg, p_s(vg, sc)[0], S1, rho, eta, n_it)
        sens.append([float(sc), e / 1e9, (e / E1 - 1) * 100, fx.max() / 1e3, (fx.max() / fx1.max() - 1) * 100,
                     "yes" if (1 - e / E1) * 100 <= max_loss + 1e-9 else "no"])
    ok_rows = [i for i, r in enumerate(sens) if r[5] == "yes"]
    best_i = min(ok_rows, key=lambda i: sens[i][3]) if ok_rows else None
    tables["Q14 S-curve sensitivity (scale of the coefficients)"] = (
        ["scale k", "E (GWh/year)", "E vs rotor-1 (%)", "F_x,max (kN)", "F_x,max vs rotor-1 (%)",
         f"loss <= {fmt(max_loss)} %"], sens)
    res["marks"]["Q14 S-curve sensitivity (scale of the coefficients)"] = dict(
        rows={best_i: "best"} if best_i is not None else {}, cells=set())
    res["sens"] = sens
    if best_i is not None:
        L.add("II.4", f"Best scale with an energy loss <= {fmt(max_loss)} %", "k", sens[best_i][0], status="chosen",
              note=f"F_x,max {fmt(sens[best_i][3])} kN ({fmt(sens[best_i][4])} %), E {fmt(sens[best_i][2])} %; "
                   "set it in Inputs -> S-shape power curve -> scale")
    L.text("II.4", "Interest of the S curve: the rotor is unloaded around v_n, where the thrust peaks, so the "
           "maximum drag on blades, tower and foundation drops for a small loss of energy (only the hours around "
           "v_n are affected). Drawback: some energy is lost and the control (pitch) must follow the S law.")

    res["seconds"] = time.time() - t0
    res["n_checks"] = sum(1 for s in L.steps if s.get("status") in ("OK", "check", "FAIL"))
    res["fails"] = [s for s in L.steps if s.get("status") in ("check", "FAIL")]
    return res
