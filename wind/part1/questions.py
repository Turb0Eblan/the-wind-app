"""Questions and subquestions of Part 1 (BE1_Rotor_Design.pdf) for the Report page.
See wind/core/qspec.py for the meaning of Q, Sub, I, E, R."""
import numpy as np

from ..core.qspec import Q, Sub, I, E, R


def _d(r, lam):
    """Blade design of the sweep for a given lambda_R."""
    return r["designs"][f"lambda_R = {lam:g}"]


def _lams(r):
    return [d["lamR"] for d in r["designs"].values()]


# inputs used by several questions
I_N = I("N", src="rotor.N")
I_R = I("R", src="rotor.R")
I_A = I("a", src="design.a")
I_ALPHA = I("alpha", "design angle of attack (Q3)", lambda P, r: r["alpha"], "deg")
I_CL = I("CL", "lift coefficient at the design alpha", lambda P, r: r["CL"])
I_CD = I("CD", "drag coefficient at the design alpha", lambda P, r: r["CD"])
I_CLT = I("CL", "lift coefficient table (course file)", lambda P, r: r["airfoil"]["CL"])
I_CDT = I("CD", "drag coefficient table (course file)", lambda P, r: r["airfoil"]["CD"])
I_AT = I("alpha", "angles of attack of the table", lambda P, r: r["airfoil"]["alpha"], "deg")
I_RD = I("r_d", "centre of the blade elements r/R (Q5)", lambda P, r: _d(r, 1)["rd"])
I_DR = I("dr", src="rotor.dr")

EQ_LAM = E("lambda = lambda_R x r_d", "lambda")
EQ_BETA = E("tan(beta) = (1 - a) / lambda", "beta")
EQ_BT = E("beta_t = beta - alpha", "beta_t")
EQ_C = E("c/R = 8 pi r_d a (1 - a) / (N CL) x 1 / ((lambda + (1 - a) CD/CL) sqrt(lambda^2 + (1 - a)^2))", "c/R")
EQ_W2 = E("W2 = (1 - a)^2 + lambda^2", "W2")
EQ_CM = E("CM = N/pi x dr x sum(W2 x c/R x r_d (CL sin(beta) - CD cos(beta)))", "CM")
EQ_CT = E("CT = N/pi x dr x sum(W2 x c/R (CL cos(beta) + CD sin(beta)))", "CT")
EQ_CP = E("CP = CM x lambda_R", "CP")
EQ_SB = E("S_B/S_D = N/pi x sum(c/R x dr x cos(beta_t))", "S_B/S_D")


def _blade_results(key):
    """Results of a blade design: key(r) -> design dict."""
    return [R("c/R at the root (r_d = 0.175)", lambda P, r: key(r)["c"][0], sym="c/R"),
            R("c/R at the tip (r_d = 0.975)", lambda P, r: key(r)["c"][-1]),
            R("beta_t at the root", lambda P, r: key(r)["bt"][0], "deg", sym="beta_t"),
            R("beta_t at the tip", lambda P, r: key(r)["bt"][-1], "deg"),
            R("beta at the root / tip", lambda P, r: f"{key(r)['beta'][0]:.2f} / {key(r)['beta'][-1]:.2f}", "deg",
              sym="beta"),
            R("lambda at the root / tip", lambda P, r: f"{key(r)['lam'][0]:.3f} / {key(r)['lam'][-1]:.3f}",
              sym="lambda")]


def _q12(case, text, extra_input, chart, table):
    def comp(k, what, unit=""):
        return R(f"{what}: design / {case}", lambda P, r: f"{r['q12']['base'][k] * (100 if k == 'SB' else 1):.4f}"
                 f"  /  {r['q12'][case][k] * (100 if k == 'SB' else 1):.4f}", unit, sym=what)
    if case == "alpha":         # the second angle changes CL and CD; a stays 1/3
        inputs = [I("lambda_R", src="case.lam"), extra_input, I_A, I_N, I_RD, I_DR,
                  I("polar", "CL and CD tables of the course files", lambda P, r: r["airfoil"]["alpha"], "deg")]
        first = [E("CL, CD = polar(alpha_b)", "CL")]
    else:                       # the second induction factor; CL and CD stay at the design angle
        inputs = [I("lambda_R", src="case.lam"), extra_input, I_N, I_RD, I_DR, I_CL, I_CD]
        first = []
    return Sub(text,
               inputs=inputs,
               eqs=first + [EQ_LAM, EQ_BETA, EQ_C, EQ_W2, EQ_CM, EQ_CT, EQ_CP],
               results=[R("case", lambda P, r: r["q12"][case]["label"]),
                        comp("CP", "CP"), comp("CM", "CM"), comp("CT", "CT"), comp("SB", "S_B/S_D", "%"),
                        R("CP change", lambda P, r: (r["q12"][case]["CP"] / r["q12"]["base"]["CP"] - 1) * 100, "%")],
               charts=[chart], tables=["Q12 Comparison lambda_R = 7", table])


QUESTIONS = [
    Q(1, "Lift and drag of the NACA 0018 airfoil", [
        Sub("Plot CL, CD and the lift-to-drag ratio CL/CD against alpha (Re = 2e6), for 0-180 deg and 0-25 deg.",
            inputs=[I_AT, I_CLT, I_CDT, I("Re", src="design.re")],
            eqs=[E("LDR = CL / CD", "LDR")],
            results=[R("highest CL/CD", lambda P, r: r["best"][3], sym="LDR"),
                     R("reached at alpha", lambda P, r: r["best"][0], "deg"),
                     R("highest CL below 25 deg", lambda P, r: r["stall"][1])],
            charts=["Q1 CL, CD, CL/CD  (0 - 180 deg)", "Q1 CL, CD, CL/CD  (0 - 25 deg)"],
            tables=["Airfoil polar (chosen Re)"]),
    ]),
    Q(2, "Stall angle of attack", [
        Sub("Define the stall angle of attack and give its value.",
            inputs=[I_AT, I_CLT, I_CDT],
            eqs=[E("alpha_stall = argmax CL", "alpha_stall")],
            results=[R("stall angle", lambda P, r: r["stall"][0], "deg", sym="alpha_stall"),
                     R("CL at stall", lambda P, r: r["stall"][1]),
                     R("CD at stall", lambda P, r: r["stall"][2]),
                     R("meaning", lambda P, r: "beyond this angle the flow separates from the suction side: "
                                              "CL drops and CD rises")],
            charts=["Q1 CL, CD, CL/CD  (0 - 25 deg)"], tables=["Q4 Stall and best L/D"]),
    ]),
    Q(3, "Best lift-to-drag angle", [
        Sub("Determine the angle of best lift-to-drag ratio; it is kept for the rest of the design.",
            inputs=[I_AT, I_CLT, I_CDT, I("alpha_max", src="design.search_max")],
            eqs=[E("LDR = CL / CD", "LDR"), E("alpha_opt = argmax LDR", "alpha_opt")],
            results=[R("best L/D angle", lambda P, r: r["best"][0], "deg", sym="alpha_opt"),
                     R("CL/CD there", lambda P, r: r["best"][3], sym="LDR"),
                     R("CL, CD there", lambda P, r: f"{r['best'][1]:.4f}, {r['best'][2]:.4f}"),
                     R("design angle used next", lambda P, r: r["alpha"], "deg")],
            charts=["Q1 CL, CD, CL/CD  (0 - 25 deg)"], tables=["Q4 Stall and best L/D"]),
    ]),
    Q(4, "Summary table: stall and best L/D", [
        Sub("Summarise CL, CD and CL/CD for the stall and the best lift-to-drag angles.",
            inputs=[I("alpha_stall", "stall angle (Q2)", lambda P, r: r["stall"][0], "deg"),
                    I("alpha_opt", "best L/D angle (Q3)", lambda P, r: r["best"][0], "deg"), I_CLT, I_CDT],
            eqs=[E("LDR_stall = CL(alpha_stall) / CD(alpha_stall)", "LDR_stall"),
                 E("LDR_opt = CL(alpha_opt) / CD(alpha_opt)", "LDR_opt")],
            results=[R("stall: CL, CD", lambda P, r: f"{r['stall'][1]:.4f}, {r['stall'][2]:.4f}"),
                     R("stall: CL/CD", lambda P, r: r["stall"][3], sym="LDR_stall"),
                     R("best L/D: CL, CD", lambda P, r: f"{r['best'][1]:.4f}, {r['best'][2]:.4f}"),
                     R("best L/D: CL/CD", lambda P, r: r["best"][3], sym="LDR_opt")],
            charts=["Q1 CL, CD, CL/CD  (0 - 25 deg)"], tables=["Q4 Stall and best L/D"]),
    ]),
    Q(5, "Blade elements", [
        Sub("Divide the span from r = 0.15 R to R into 17 elements of 0.05 R and give r_d,i = r_i/R at their centres.",
            inputs=[I("r_start", src="rotor.r_start"), I_DR, I("m", src="rotor.m")],
            eqs=[E("r_d = r_start + (i - 0.5) x dr", "r_d")],
            results=[R("first element r_d,1", lambda P, r: _d(r, 1)["rd"][0], sym="r_d"),
                     R("last element r_d,17", lambda P, r: _d(r, 1)["rd"][-1]),
                     R("number of elements", lambda P, r: len(_d(r, 1)["rd"]))],
            tables=["Q6 Blade table lambda_R = 1"]),
    ]),
    Q(6, "Blade tables for lambda_R = 1 to 10", [
        Sub("Blade table for lambda_R = 1: r_d, lambda, beta, alpha, beta_t, CL, CD and c/R for the 17 elements.",
            inputs=[I("lambda_R", "design tip speed ratio", lambda P, r: 1.0), I_RD, I_A, I_N, I_ALPHA, I_CL, I_CD],
            eqs=[EQ_LAM, EQ_BETA, EQ_BT, EQ_C],
            results=_blade_results(lambda r: _d(r, 1)),
            charts=["Q6 Twist and flow angle"], tables=["Q6 Blade table lambda_R = 1"]),
        Sub("The same table for lambda_R = 2 to 10.",
            inputs=[I("lambda_R", "design tip speed ratios", lambda P, r: _lams(r)), I_RD, I_A, I_N, I_ALPHA,
                    I_CL, I_CD],
            eqs=[EQ_LAM, EQ_BETA, EQ_BT, EQ_C],
            results=[R("c/R at the tip, lambda_R = 2", lambda P, r: _d(r, 2)["c"][-1], sym="c/R"),
                     R("c/R at the tip, lambda_R = 10", lambda P, r: _d(r, 10)["c"][-1]),
                     R("beta_t at the tip, lambda_R = 2 / 10",
                       lambda P, r: f"{_d(r, 2)['bt'][-1]:.2f} / {_d(r, 10)['bt'][-1]:.2f}", "deg", sym="beta_t")],
            charts=["Q6 Twist and flow angle"],
            tables=[f"Q6 Blade table lambda_R = {k}" for k in range(2, 11)] + ["Q10-Q11 Summary over lambda_R"]),
    ]),
    Q(7, "Chord distribution c(r_d)", [
        Sub("Plot c(r_d) for lambda_R = 1 to 10 with an orthonormal view, so that it looks like a real blade.",
            inputs=[I("c/R", "dimensionless chord (Q6)", lambda P, r: _d(r, 7)["c"]), I_RD, I_R],
            eqs=[E("c = c/R x R", "c")],
            results=[R("chord at the root, lambda_R = 1", lambda P, r: _d(r, 1)["c"][0] * P["rotor.R"], "m", sym="c"),
                     R("chord at the root, lambda_R = 10", lambda P, r: _d(r, 10)["c"][0] * P["rotor.R"], "m"),
                     R("chord at the tip, lambda_R = 10", lambda P, r: _d(r, 10)["c"][-1] * P["rotor.R"], "m")],
            charts=["Q7 Chord c(r/R), all lambda_R", "Q7 Chord c(r/R), lambda_R >= 4", "Q7 Blade planforms to scale"],
            tables=["Q10-Q11 Summary over lambda_R"]),
    ]),
    Q(8, "Slow turbine: small lambda_R", [
        Sub("Comment on the chord for small lambda_R values: why is it not realistic?",
            inputs=[I("lambda_R", "design tip speed ratio", lambda P, r: 1.0), I_RD, I_N, I_CL],
            eqs=[EQ_LAM, EQ_C],
            results=[R("c/R at the root, lambda_R = 1", lambda P, r: _d(r, 1)["c"][0], sym="c/R"),
                     R("c/R at the tip, lambda_R = 1", lambda P, r: _d(r, 1)["c"][-1]),
                     R("blade surface S_B/S_D, lambda_R = 1", lambda P, r: _d(r, 1)["SB"] * 100, "%")],
            charts=["Q7 Chord c(r/R), all lambda_R"], tables=["Q6 Blade table lambda_R = 1"]),
        Sub("American wind turbine (Fig. 2): measure c at the blade tip and find the lambda_R giving the same chord.",
            inputs=[I("N", src="match.q8_N"), I("r_d", src="match.q8_rd"), I("c_meas", src="match.q8_c"), I_A,
                    I_CL, I_CD],
            eqs=[EQ_LAM, EQ_C, E("c/R(lambda_R) = c_meas", "lambda_R")],
            results=[R("lambda_R found", lambda P, r: r["match"]["q8"]["lam"], sym="lambda_R"),
                     R("typical range for multi-blade turbines", lambda P, r: "about 1 to 2 (CPcurves_WindTurbines)")],
            charts=["Q8/Q9 lambda_R from measured chord"]),
    ]),
    Q(9, "Fast turbine: lambda_R of the V90", [
        Sub("Same method for the turbine of Fig. 1, with the chord measured at mid span (r_d about 0.5).",
            inputs=[I("N", src="match.q9_N"), I("r_d", src="match.q9_rd"), I("c_meas", src="match.q9_c"), I_A,
                    I_CL, I_CD],
            eqs=[EQ_LAM, EQ_C, E("c/R(lambda_R) = c_meas", "lambda_R")],
            results=[R("lambda_R found", lambda P, r: r["match"]["q9"]["lam"], sym="lambda_R"),
                     R("typical range for 3-blade turbines", lambda P, r: "about 6 to 9 (CPcurves_WindTurbines)")],
            charts=["Q8/Q9 lambda_R from measured chord"]),
    ]),
    Q(10, "Blade surface S_B/S_D", [
        Sub("Percentage of the rotor disk occupied by the blades (projection of the blades on the rotor plane).",
            inputs=[I_N, I("c/R", "dimensionless chord (Q6)", lambda P, r: _d(r, 7)["c"]),
                    I("beta_t", "twist angle (Q6)", lambda P, r: _d(r, 7)["bt"], "deg"), I_DR],
            eqs=[E("S_D = pi R^2", "S_D"), EQ_SB],
            results=[R("S_B/S_D at lambda_R = 7", lambda P, r: _d(r, 7)["SB"] * 100, "%", sym="S_B/S_D"),
                     R("S_B/S_D at lambda_R = 1", lambda P, r: _d(r, 1)["SB"] * 100, "%")],
            tables=["Q10-Q11 Summary over lambda_R"]),
        Sub("Plot S_B/S_D in % against lambda_R on a log/log scale and comment.",
            inputs=[I("lambda_R", "design tip speed ratios", lambda P, r: _lams(r)), I_N],
            eqs=[EQ_SB, E("S_B/S_D = C x lambda_R^k", "k")],
            results=[R("S_B/S_D at lambda_R = 1 / 10",
                       lambda P, r: f"{_d(r, 1)['SB'] * 100:.1f} / {_d(r, 10)['SB'] * 100:.2f}", "%", sym="S_B/S_D"),
                     R("log-log slope k", lambda P, r: r["sb_fit"][0], sym="k"),
                     R("reading", lambda P, r: f"S_B/S_D ~ lambda_R^{r['sb_fit'][0]:.2f}: a fast rotor needs much "
                                              "less blade material")],
            charts=["Q10 S_B/S_D vs lambda_R (log-log)"], tables=["Q10-Q11 Summary over lambda_R"]),
    ]),
    Q(11, "CT, CM and CP against lambda_R", [
        Sub("Calculate CT, CM and CP as a function of the design parameter lambda_R.",
            inputs=[I("lambda_R", "design tip speed ratios", lambda P, r: r["fine"]["lam"]), I_N, I_A, I_RD, I_DR,
                    I_CL, I_CD],
            eqs=[EQ_LAM, EQ_BETA, EQ_C, EQ_W2, EQ_CM, EQ_CT, EQ_CP],
            results=[R("highest CP", lambda P, r: float(np.max(r["fine"]["CP"])), sym="CP"),
                     R("at lambda_R", lambda P, r: float(r["fine"]["lam"][int(np.argmax(r["fine"]["CP"]))])),
                     R("CP at lambda_R = 7", lambda P, r: _d(r, 7)["CP"]),
                     R("CM at lambda_R = 7", lambda P, r: _d(r, 7)["CM"], sym="CM"),
                     R("CT (same for every lambda_R)", lambda P, r: _d(r, 7)["CT"], sym="CT")],
            charts=["Q11 CP, CT, CM vs lambda_R"], tables=["Q10-Q11 Summary over lambda_R"]),
        Sub("Effect of the lift-to-drag ratio on CP(lambda_R).",
            inputs=[I("lambda_R", "design tip speed ratios", lambda P, r: r["fine"]["lam"]),
                    I("LDR", "lift-to-drag ratios compared", lambda P, r: list(r["fine"]["ldr"].keys()))],
            eqs=[E("CP = CM x lambda_R", "CP")],
            results=[R("CP without drag at lambda_R = 7",
                       lambda P, r: float(np.interp(7, r["fine"]["lam"], r["fine"]["CP_nodrag"])), sym="CP"),
                     R("CP with the airfoil drag at lambda_R = 7", lambda P, r: _d(r, 7)["CP"])],
            charts=["Q11 CP vs lambda_R and L/D"]),
    ]),
    Q(12, "Case study lambda_R = 7", [
        _q12("alpha", "a) Use alpha = alpha_stall instead of the best L/D angle; compare c(r_d), CP, CM and CT.",
             I("alpha_b", src="case.alpha_b"), "Q12a design alpha vs second alpha",
             "Q12 Blade table 12a: alpha = 14 deg (stall), a = 0.3333"),
        _q12("a", "b) Use a = 0.2 instead of a = 1/3; compare c(r_d), CP, CM and CT.",
             I("a", "second induction factor", src="case.a_b"), "Q12b design a vs second a",
             "Q12 Blade table 12b: alpha = 9 deg, a = 0.2"),
    ]),
    Q("Extra", "Power curve of a V90-size rotor", [
        Sub("Power curve with the designed rotor (not asked in the task).",
            inputs=[I("rho", src="power.rho"), I_R, I("P_n", src="power.Pn"),
                    I("CP", "CP of the rotor at lambda_R = 7", lambda P, r: r["power"]["CP"])],
            eqs=[E("P = 0.5 rho pi R^2 CP v1^3", "P"), E("v_r = (P_n / (0.5 rho pi R^2 CP))^(1/3)", "v_r")],
            results=[R("rated wind speed", lambda P, r: r["power"]["vr"], "m/s", sym="v_r"),
                     R("rated power", lambda P, r: P["power.Pn"], "kW", sym="P")],
            charts=["Power curve (V90 size)"], tables=["Power curve"]),
    ]),
]
