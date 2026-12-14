"""Charts of Part 2 (annual energy yield). Each function draws on a matplotlib Figure from a run result."""
import numpy as np

from ..core.calc import fmt

C_OFF, C_ON = "#1f4e79", "#c55a11"


def _sites(r):
    return [(r["sites"]["off"], C_OFF), (r["sites"]["on"], C_ON)]


def distribution(fig, r):
    ax = fig.add_subplot(1, 1, 1)
    for k, (s, c) in enumerate(_sites(r)):
        ax.bar(s["v"] + (k - 0.5) * 0.4, s["h"], 0.4, color=c, label=f"{s['name']} (mean {s['vmean']:.2f} m/s)")
    ax.set_xlabel("wind speed v1 (m/s)")
    ax.set_ylabel("hours per year (h/year)")
    ax.set_title("Q1 Wind speed distribution")
    ax.legend()


def energy_density(fig, r):
    ax = fig.add_subplot(1, 1, 1)
    for k, (s, c) in enumerate(_sites(r)):
        ax.bar(s["v"] + (k - 0.5) * 0.4, s["e"], 0.4, color=c, label=s["name"])
        i = int(np.argmax(s["e"]))
        ax.annotate(f"{s['name']}: most energetic {fmt(s['v'][i])} m/s, most frequent {fmt(s['v_freq'])} m/s",
                    (s["v"][i], s["e"][i]), xytext=(14, -14 - 16 * k), textcoords="offset points", color=c, fontsize=8)
    ax.axvline(r["params"]["rotor.v_out"], color="#999999", ls=":", lw=0.8)
    ax.set_xlabel("wind speed v1 (m/s)")
    ax.set_ylabel("wind energy (kWh/m2/year)")
    ax.set_title("Q2 Wind energy per unit area and per year, e = 0.5 rho v1^3 N_h")
    ax.legend(loc="upper right")


def energy_cumulated(fig, r):
    ax = fig.add_subplot(1, 2, 1)
    ax2 = fig.add_subplot(1, 2, 2)
    for s, c in _sites(r):
        ax.plot(s["v"], s["ecum"], "o-", ms=3, color=c, label=s["name"])
        ax2.plot(s["v"], s["ecum"] / s["etot"] * 100, "o-", ms=3, color=c, label=s["name"])
    for a in (ax, ax2):
        a.axvline(r["params"]["rotor.v_in"], color="#999999", ls=":", lw=0.8)
        a.axvline(r["params"]["rotor.v_out"], color="#999999", ls=":", lw=0.8)
        a.set_xlabel("wind speed v1 (m/s)")
        a.legend()
    ax.set_ylabel("cumulated energy (kWh/m2/year)")
    ax.set_title("Q3 Cumulated wind energy")
    ax2.set_ylabel("cumulated energy (% of the site total)")
    ax2.set_title("Q3 Same, in % of the total")


def cp_curve(fig, r):
    c = r["cp"]
    ax = fig.add_subplot(1, 1, 1)
    ax.plot(c["lam"], c["cp"], "o-")
    ax.plot([c["lam_opt"]], [c["cpmax"]], "*", ms=14, color="#2e7d32")
    ax.annotate(f"CP max = {c['cpmax']:.3f} at lambda_R = {fmt(c['lam_opt'])}", (c["lam_opt"], c["cpmax"]),
                xytext=(10, 0), textcoords="offset points", color="#2e7d32")
    ax.axhline(0, color="#333333", lw=0.6)
    ax.set_xlabel("tip speed ratio lambda_R")
    ax.set_ylabel("CP (electrical)")
    ax.set_title("Q4 Power coefficient of the rotor")


def triangles(fig, r):
    """Q5: velocity triangle at one blade section (r/R = 0.3), at a low and a higher wind speed,
    below v_n (omega follows v1) and above v_n (omega fixed, pitch control)."""
    lam = r["cp"]["lam_opt"] * 0.3
    # (v1 relative, omega relative, induction a)
    cases = [("Below v_n: omega rises with v1, lambda = lambda_opt",
              [(0.6, 0.6, 1 / 3), (1.0, 1.0, 1 / 3)]),
             ("Above v_n: omega fixed at omega_n, the blade is pitched",
              [(1.0, 1.0, 1 / 3), (1.7, 1.0, 0.1)])]
    for k, (title, pts) in enumerate(cases):
        ax = fig.add_subplot(1, 2, k + 1)
        for j, (vs, om, a) in enumerate(pts):
            col = ["#1f4e79", "#c55a11"][j]
            ax_v = (1 - a) * vs
            tang = lam * om
            ax.annotate("", xy=(0, ax_v), xytext=(0, 0), arrowprops={"arrowstyle": "->", "color": col, "lw": 1.2})
            ax.annotate("", xy=(-tang, 0), xytext=(0, 0), arrowprops={"arrowstyle": "->", "color": col, "lw": 1.2, "ls": "--"})
            ax.annotate("", xy=(0, ax_v), xytext=(-tang, 0), arrowprops={"arrowstyle": "->", "color": col, "lw": 2.2})
            beta = np.degrees(np.arctan2(ax_v, tang))
            lab = "low wind" if j == 0 else "higher wind"
            ax.text(-tang - 0.05, 0.05 + 0.12 * j, f"{lab}: beta = {beta:.0f} deg", color=col, fontsize=8, ha="left")
        ax.set_aspect("equal")
        ax.set_xlim(-lam * 1.15, 0.4)
        ax.set_ylim(-0.15, 1.7)
        ax.set_title(title, fontsize=9)
        ax.set_xlabel("tangential speed  - omega r")
        ax.set_ylabel("axial speed  v = (1 - a) v1")
    fig.suptitle("Q5 Velocity triangles at r/R = 0.3 (qualitative)\nBelow v_n the triangle only grows: beta and "
                 "alpha stay at the best value (CP = CP_max).\nAbove v_n beta grows; the blade is pitched so alpha "
                 "stays low, CP drops and P = P_n.", fontsize=8)


def _sweep(fig, r, what):
    sw = r["sweep"]
    if what == "E":
        ax = fig.add_subplot(1, 1, 1)
        for (k, s), c in zip(r["sites"].items(), (C_OFF, C_ON)):
            ax.plot(sw[k]["vn"], sw[k]["E"] / 1e9, "o-", ms=3, color=c, label=s["name"])
            ch = r["choice"][k]
            ax.plot([ch["vn"]], [ch["E"] / 1e9], "*", ms=14, color="#2e7d32")
            ax.annotate(f"chosen v_n = {fmt(ch['vn'])} m/s", (ch["vn"], ch["E"] / 1e9), xytext=(8, -14),
                        textcoords="offset points", color="#2e7d32", fontsize=8)
        ax.set_ylabel("E (GWh/year)")
        ax.set_title(f"Q7 Annual energy E(v_n), D = {fmt(r['params']['rotor.D'])} m")
        ax.legend()
        ax.set_xlabel("nominal wind speed v_n (m/s)")
        return
    if what == "Pn":
        ax = fig.add_subplot(1, 1, 1)
        k = "off"
        ax.plot(sw[k]["vn"], sw[k]["Pn"] / 1e6, "o-", ms=3)
        for kk, c in (("off", C_OFF), ("on", C_ON)):
            ch = r["choice"][kk]
            ax.plot([ch["vn"]], [ch["Pn"] / 1e6], "*", ms=14, color=c)
            ax.annotate(f"{r['sites'][kk]['name']}: {ch['Pn'] / 1e6:.2f} MW", (ch["vn"], ch["Pn"] / 1e6),
                        xytext=(-110, 10), textcoords="offset points", color=c, fontsize=8)
        ax.axhline(float(r["params"]["choice.pn_max"]), color="#c62828", ls="--", lw=0.8)
        ax.text(sw[k]["vn"][0], float(r["params"]["choice.pn_max"]), " largest commercial turbine", color="#c62828",
                va="bottom", fontsize=8)
        ax.set_xlabel("nominal wind speed v_n (m/s)")
        ax.set_ylabel("P_n (MW)")
        ax.set_title("Q7 Nominal power P_n(v_n) = 0.5 rho S v_n^3 CP_max (same for both sites)")
        return
    for j, ((k, s), c) in enumerate(zip(r["sites"].items(), (C_OFF, C_ON))):
        ax = fig.add_subplot(1, 2, j + 1)
        ax.plot(sw[k]["vn"], sw[k]["Eadim"], "o-", ms=3, color=c, label="E_adim = E / E_max")
        ax.plot(sw[k]["vn"], sw[k]["LF"], "s-", ms=3, color="#548235", label="LF")
        ch = r["choice"][k]
        ax.axhline(ch["target"], color="#548235", ls=":", lw=0.8)
        ax.axvline(ch["vn"], color="#2e7d32", ls="--", lw=0.8)
        ax.annotate(f"v_n = {fmt(ch['vn'])}: E_adim {ch['Eadim']:.2f}, LF {ch['LF'] * 100:.1f} %",
                    (ch["vn"], ch["LF"]), xytext=(6, 10), textcoords="offset points", fontsize=8, color="#2e7d32")
        ax.set_ylim(0, 1.05)
        ax.set_xlabel("nominal wind speed v_n (m/s)")
        ax.set_title(f"Q7 {s['name']}: E_adim and LF")
        ax.legend(loc="center right", fontsize=8)


def e_vn(fig, r):
    _sweep(fig, r, "E")


def eadim_lf(fig, r):
    _sweep(fig, r, "LF")


def pn_vn(fig, r):
    _sweep(fig, r, "Pn")


def power_curves(fig, r):
    r2 = r["rotor2"]
    r1 = r["rotor1"]
    ax = fig.add_subplot(1, 1, 1)
    ax.plot(r2["vfine"], r2["pfine0"] / 1e6, label=f"rotor-0 D = {fmt(r['params']['rotor.D'])} m, v_n = {fmt(r1['vn0'])}")
    ax.plot(r2["vfine"], r2["pfine1"] / 1e6, label=f"rotor-1 D' = {r1['D']:.0f} m, v_n' = {fmt(r1['vn'])}")
    ax.axhline(r1["Pn"] / 1e6, color="#999999", ls=":", lw=0.8)
    ax.set_xlabel("wind speed v1 (m/s)")
    ax.set_ylabel("P (MW)")
    ax.set_title("Q11 Power curves at the same P_n (North Sea)")
    ax.legend()


def s_curve(fig, r):
    r2 = r["rotor2"]
    ax = fig.add_subplot(1, 1, 1)
    ax.plot(r2["vfine"], r2["pfine1"] / 1e6, "--", label="rotor-1")
    ax.plot(r2["vfine"], r2["pfine2"] / 1e6, "-", lw=2, label=f"rotor-2 (S curve, k = {fmt(r2['scale'])})")
    ax.plot(r2["vk"], r2["p2k"] / 1e6, "o", color="#c55a11")
    for x in r2["vk"]:
        ax.axvline(x, color="#dddddd", lw=0.6)
    ax.axhline(r2["pmin"] / 1e6, color="#999999", ls=":", lw=0.8)
    ax.text(r2["vfine"][0], r2["pmin"] / 1e6, " P_min", va="bottom", fontsize=8)
    ax.set_xlim(r2["vmin"] - 3, r2["vk"][-1] + 4)
    ax.set_xlabel("wind speed v1 (m/s)")
    ax.set_ylabel("P (MW)")
    ax.set_title("Q13 Rotor-1 and rotor-2 power curves")
    ax.legend()


def drag(fig, r):
    d = r["drag"]
    ax = fig.add_subplot(1, 1, 1)
    for key, lab in (("fx0", "rotor-0"), ("fx1", "rotor-1"), ("fx2", "rotor-2 (S curve)")):
        if key in d:
            ax.plot(d["v"], d[key] / 1e3, "o-", ms=3, label=f"{lab}, max {d[key].max() / 1e3:.0f} kN")
    ax.set_xlabel("wind speed v1 (m/s)")
    ax.set_ylabel("rotor drag F_x (kN)")
    ax.set_title("Q12 / Q14 Rotor drag F_x(v1)")
    ax.legend()


def sensitivity(fig, r):
    s = np.array([[row[0], row[2], row[4]] for row in r["sens"]], dtype=float)
    ax = fig.add_subplot(1, 1, 1)
    ax.plot(-s[:, 1], -s[:, 2], "o-")
    for k, e, f in s:
        ax.annotate(f"k = {k:g}", (-e, -f), xytext=(4, -10), textcoords="offset points", fontsize=7)
    ml = float(r["params"]["scurve.max_loss"])
    ax.axvline(ml, color="#c62828", ls="--", lw=0.8)
    ax.text(ml, 0, f" accepted loss {fmt(ml)} %", color="#c62828", fontsize=8)
    ax.set_xlabel("energy lost vs rotor-1 (%)")
    ax.set_ylabel("F_x,max reduction vs rotor-1 (%)")
    ax.set_title("Q14 S curve: drag reduction against energy loss (scale k of Table 4 coefficients)")


CHARTS = [
    ("Q1 Wind speed distribution", distribution),
    ("Q2 Wind energy per m2 per year", energy_density),
    ("Q3 Cumulated wind energy", energy_cumulated),
    ("Q4 CP(lambda_R)", cp_curve),
    ("Q5 Velocity triangles", triangles),
    ("Q7 E(v_n)", e_vn),
    ("Q7 E_adim and LF (v_n)", eadim_lf),
    ("Q7 P_n(v_n)", pn_vn),
    ("Q11 Rotor-0 / rotor-1 power curves", power_curves),
    ("Q12/Q14 Rotor drag F_x(v1)", drag),
    ("Q13 S-shape power curve", s_curve),
    ("Q14 S curve sensitivity", sensitivity),
]
