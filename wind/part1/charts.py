"""Charts of the report. Each function draws on a matplotlib Figure from a run result."""
import numpy as np
from matplotlib.patches import Circle

from ..core.calc import fmt


def _airfoil(fig, r, amax):
    af = r["airfoil"]
    m = af["alpha"] <= amax + 1e-9
    ax = fig.add_subplot(1, 2, 1)
    ax.plot(af["alpha"][m], af["CL"][m], "o-", ms=3, label="CL")
    ax.plot(af["alpha"][m], af["CD"][m], "s-", ms=3, label="CD")
    ax.set_xlabel("angle of attack alpha (deg)")
    ax.set_ylabel("CL, CD")
    ax.set_title(f"NACA 0018, Re = {r['params']['design.re']}, 0 - {fmt(amax)} deg")
    ax2 = fig.add_subplot(1, 2, 2)
    ax2.plot(af["alpha"][m], af["LDR"][m], "o-", ms=3, color="#548235", label="CL/CD")
    ax2.set_xlabel("angle of attack alpha (deg)")
    ax2.set_ylabel("lift-to-drag ratio CL/CD")
    ax2.set_title("Lift-to-drag ratio")
    for (a, cl, cd, q), name, col in ((r["best"], "best L/D", "#1f4e79"), (r["stall"], "stall", "#c62828")):
        if a <= amax:
            ax.axvline(a, color=col, lw=0.8, ls="--")
            ax.annotate(f"{name} {fmt(a)} deg", (a, cl), xytext=(4, 4), textcoords="offset points", color=col)
            ax2.axvline(a, color=col, lw=0.8, ls="--")
            ax2.annotate(f"{name}\n{fmt(a)} deg, {fmt(q)}", (a, q), xytext=(4, -24), textcoords="offset points",
                         color=col)
    ax.legend()


def airfoil_full(fig, r):
    _airfoil(fig, r, 180)


def airfoil_zoom(fig, r):
    _airfoil(fig, r, 25)


def chord_all(fig, r):
    ax = fig.add_subplot(1, 1, 1)
    for d in r["designs"].values():
        ax.plot(d["rd"], d["c"], "o-", ms=2.5, label=d["label"])
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, max(float(d["c"].max()) for d in r["designs"].values()) * 1.04)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("r / R")
    ax.set_ylabel("c / R")
    ax.set_title("Q7 Chord c(r/R), orthonormal axes")
    ax.legend(fontsize=8, ncol=2)


def chord_zoom(fig, r):
    """Same chord curves, only the lambda_R >= 4 designs (readable scale)."""
    ax = fig.add_subplot(1, 1, 1)
    for d in r["designs"].values():
        if d["lamR"] >= 4 - 1e-9:
            ax.plot(d["rd"], d["c"], "o-", ms=2.5, label=d["label"])
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, max([float(d["c"].max()) for d in r["designs"].values() if d["lamR"] >= 4 - 1e-9] or [1]) * 1.05)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("r / R")
    ax.set_ylabel("c / R")
    ax.set_title("Q7 Chord distribution, lambda_R >= 4 (orthonormal axes)")
    ax.legend(fontsize=8)


def blade_shapes(fig, r):
    """Each blade drawn to scale: pitch axis at quarter chord, from the hub to the tip."""
    ds = list(r["designs"].values())
    n = len(ds)
    cols = 5 if n > 4 else n
    rows = int(np.ceil(n / cols))
    P = r["params"]
    rh, rj = float(P["rotor.r_hub"]), float(P["rotor.r_junction"])
    cmax = max(float(d["c"].max()) for d in ds)
    for k, d in enumerate(ds):
        ax = fig.add_subplot(rows, cols, k + 1)
        rd, c = d["rd"], d["c"]
        x = np.concatenate([[rd[0] - d["dr"] / 2], rd, [rd[-1] + d["dr"] / 2]])
        cc = np.concatenate([[c[0]], c, [c[-1]]])
        ax.fill_between(x, -0.25 * cc, 0.75 * cc, color="#c9d6e3", ec="#1f4e79", lw=0.8)
        ax.plot([rh, x[0]], [0, 0], color="#555555", lw=2)
        ax.add_patch(Circle((0, 0), rh, color="#888888"))
        ax.axvline(rj, color="#999999", lw=0.5, ls=":")
        ax.set_xlim(-0.08, 1.05)
        ax.set_ylim(-0.25 * cmax - 0.05, 0.75 * cmax + 0.05)
        ax.set_aspect("equal")
        ax.set_title(f"lambda_R = {fmt(d['lamR'])}", fontsize=8)
        ax.tick_params(labelsize=7)
        ax.grid(False)
    fig.suptitle("Blade planforms to scale (x = r/R, y = c/R, pitch axis at c/4)", fontsize=9)


def twist(fig, r):
    ax = fig.add_subplot(1, 2, 1)
    for d in r["designs"].values():
        ax.plot(d["rd"], d["bt"], "o-", ms=2.5, label=d["label"])
    ax.axhline(0, color="#333333", lw=0.6)
    ax.set_xlabel("r / R")
    ax.set_ylabel("twist angle beta_t (deg)")
    ax.set_title("Twist beta_t = beta - alpha")
    ax.legend(fontsize=7, ncol=2)
    ax2 = fig.add_subplot(1, 2, 2)
    for d in r["designs"].values():
        ax2.plot(d["rd"], d["beta"], "o-", ms=2.5)
    ax2.set_xlabel("r / R")
    ax2.set_ylabel("flow angle beta (deg)")
    ax2.set_title("Flow angle beta = atan((1 - a) / lambda)")


def surface(fig, r):
    ax = fig.add_subplot(1, 1, 1)
    f = r["fine"]
    ax.loglog(f["lam"], f["SB"] * 100, "-", color="#808080", lw=1, label="smooth sweep")
    ds = list(r["designs"].values())
    ax.loglog([d["lamR"] for d in ds], [d["SB"] * 100 for d in ds], "o", color="#1f4e79", label="design tables")
    for d in ds:
        ax.annotate(f"{d['SB'] * 100:.1f} %", (d["lamR"], d["SB"] * 100), xytext=(4, 3), textcoords="offset points",
                    fontsize=7)
    if "sb_fit" in r:
        k, c0 = r["sb_fit"]
        x = np.array([ds[0]["lamR"], ds[-1]["lamR"]])
        ax.loglog(x, c0 * x ** k * 100, "--", color="#c55a11", lw=0.8, label=f"fit {fmt(c0)} lambda^{k:.2f}")
    ax.axhline(100, color="#c62828", lw=0.7, ls=":")
    ax.set_xlabel("design tip speed ratio lambda_R")
    ax.set_ylabel("S_B / S_D (%)")
    ax.set_title("Q10 Blade surface over rotor disk area (log-log)")
    ax.grid(True, which="both", color="#e5e5e5")
    ax.legend()


def coefficients(fig, r):
    f = r["fine"]
    ds = list(r["designs"].values())
    lam = [d["lamR"] for d in ds]
    ax = fig.add_subplot(1, 2, 1)
    ax.plot(f["lam"], f["CP"], "-", label="CP")
    ax.plot(f["lam"], f["CT"], "-", label="CT")
    ax.plot(lam, [d["CP"] for d in ds], "o", color="#1f4e79")
    ax.plot(lam, [d["CT"] for d in ds], "s", color="#c55a11")
    k = int(np.argmax([d["CP"] for d in ds]))
    ax.plot([ds[k]["lamR"]], [ds[k]["CP"]], "*", ms=14, color="#2e7d32", zorder=5)
    ax.annotate(f"best CP {ds[k]['CP']:.4f}\nlambda_R = {fmt(ds[k]['lamR'])}", (ds[k]["lamR"], ds[k]["CP"]),
                xytext=(8, -28), textcoords="offset points", color="#2e7d32")
    ax.axhline(16 / 27, color="#555555", lw=0.8, ls="--")
    ax.text(f["lam"][-1], 16 / 27, "Betz 16/27", ha="right", va="bottom", fontsize=8)
    ax.set_xlabel("design tip speed ratio lambda_R")
    ax.set_ylabel("CP, CT")
    ax.set_ylim(0, 1)
    ax.set_title("Q11 Power and thrust coefficients")
    ax.legend(loc="lower left")
    ax2 = fig.add_subplot(1, 2, 2)
    ax2.plot(f["lam"], f["CM"], "-", color="#548235", label="CM")
    ax2.plot(lam, [d["CM"] for d in ds], "o", color="#548235")
    ax2.set_xlabel("design tip speed ratio lambda_R")
    ax2.set_ylabel("CM")
    ax2.set_title("Q11 Torque coefficient")
    ax2.legend()


def drag_effect(fig, r):
    f = r["fine"]
    ax = fig.add_subplot(1, 1, 1)
    ax.plot(f["lam"], f["CP_nodrag"], "--", color="#333333", label="CD = 0")
    for q, cp in f["ldr"].items():
        ax.plot(f["lam"], cp, label=f"CL/CD = {fmt(q)}")
    ax.axhline(16 / 27, color="#999999", lw=0.8, ls=":")
    ax.set_ylim(0, 0.65)
    ax.set_xlabel("design tip speed ratio lambda_R")
    ax.set_ylabel("CP")
    ax.set_title("CP as a function of lambda_R and of the lift-to-drag ratio")
    ax.legend()


def _q12(fig, r, which, title):
    q = r["q12"]
    ax = fig.add_subplot(1, 2, 1)
    for d in (q["base"], q[which]):
        ax.plot(d["rd"], d["c"], "o-", ms=3, label=d["label"])
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, max(float(q["base"]["c"].max()), float(q[which]["c"].max())) * 1.1)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel("r / R")
    ax.set_ylabel("c / R")
    ax.set_title(title)
    ax.legend(fontsize=8)
    ax2 = fig.add_subplot(1, 2, 2)
    names = ["CP", "CM", "CT"]
    x = np.arange(len(names))
    for k, d in enumerate((q["base"], q[which])):
        v = [d["CP"], d["CM"], d["CT"]]
        b = ax2.bar(x + (k - 0.5) * 0.38, v, 0.38, label=d["label"])
        for rect, val in zip(b, v):
            ax2.annotate(f"{val:.4f}", (rect.get_x() + rect.get_width() / 2, val), ha="center", va="bottom",
                         fontsize=7)
    ax2.set_xticks(x, names)
    ax2.set_title("Coefficients")
    ax2.grid(axis="x", visible=False)


def q12a(fig, r):
    _q12(fig, r, "alpha", f"Q12a chord, lambda_R = {fmt(r['q12']['base']['lamR'])}")


def q12b(fig, r):
    _q12(fig, r, "a", f"Q12b chord, lambda_R = {fmt(r['q12']['base']['lamR'])}")


def matching(fig, r):
    from .engine import chord
    for k, (q, name) in enumerate((("q8", "Q8 slow turbine, Fig. 2"), ("q9", "Q9 fast turbine, Fig. 1"))):
        m = r["match"][q]
        lam = np.linspace(0.2, 6, 300) if q == "q8" else np.linspace(2, 16, 300)
        if m["lam"]:
            lam = np.linspace(min(lam[0], m["lam"] * 0.5), max(lam[-1], m["lam"] * 1.5), 300)
        ax = fig.add_subplot(1, 2, k + 1)
        c = [float(chord(np.array([m["rd"]]), x, r["params"]["design.a"], m["N"], r["CL"], r["CD"])[0]) for x in lam]
        ax.semilogy(lam, c, "-", label=f"c/R at r/R = {fmt(m['rd'])} (N = {m['N']})")
        ax.axhline(m["c"], color="#c55a11", ls="--", lw=0.8, label=f"measured c/R = {fmt(m['c'])}")
        if m["lam"]:
            ax.plot([m["lam"]], [m["c"]], "o", color="#c62828")
            ax.annotate(f"lambda_R = {fmt(m['lam'])}", (m["lam"], m["c"]), xytext=(6, 6), textcoords="offset points")
        for row in r["params"].tables["TSR"]["rows"]:
            if (q == "q8" and float(row[1]) < 3) or (q == "q9" and float(row[1]) >= 5):
                ax.axvspan(float(row[2]), float(row[3]), alpha=0.07, color="#1f4e79")
                ax.text(float(row[1]), max(c) * 0.8, row[0], rotation=90,
                        fontsize=7, va="top", ha="center", color="#555555")
        ax.set_xlabel("design tip speed ratio lambda_R")
        ax.set_ylabel("c / R")
        ax.set_title(name)
        ax.legend(fontsize=7, loc="lower left")


def power_curve(fig, r):
    p = r["power"]
    ax = fig.add_subplot(1, 1, 1)
    ax.plot(p["v"], p["P"], "-", lw=1.5)
    ax.axvline(p["vr"], color="#c55a11", ls="--", lw=0.8)
    ax.annotate(f"rated {p['vr']:.2f} m/s", (p["vr"], p["P"].max() * 0.5), xytext=(4, 0), textcoords="offset points")
    ax.set_xlabel("wind speed v1 (m/s)")
    ax.set_ylabel("power (kW)")
    ax.set_title(f"Ideal power curve, R = {fmt(r['params']['rotor.R'])} m, CP = {fmt(p['CP'])} "
                 f"(lambda_R = {fmt(p['lam'])})")


CHARTS = [
    ("Q1 CL, CD, CL/CD  (0 - 25 deg)", airfoil_zoom),
    ("Q1 CL, CD, CL/CD  (0 - 180 deg)", airfoil_full),
    ("Q7 Chord c(r/R), all lambda_R", chord_all),
    ("Q7 Chord c(r/R), lambda_R >= 4", chord_zoom),
    ("Q7 Blade planforms to scale", blade_shapes),
    ("Q6 Twist and flow angle", twist),
    ("Q8/Q9 lambda_R from measured chord", matching),
    ("Q10 S_B/S_D vs lambda_R (log-log)", surface),
    ("Q11 CP, CT, CM vs lambda_R", coefficients),
    ("Q11 CP vs lambda_R and L/D", drag_effect),
    ("Q12a design alpha vs second alpha", q12a),
    ("Q12b design a vs second a", q12b),
    ("Power curve (V90 size)", power_curve),
]
