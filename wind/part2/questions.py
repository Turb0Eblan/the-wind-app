"""Questions and subquestions of Part 2 (BE2_Energy_Yield_SGB.pdf) for the Report page.
See wind/core/qspec.py for the meaning of Q, Sub, I, E, R."""
import numpy as np

from ..core.qspec import Q, Sub, I, E, R


def _both(fn, digits=2, scale=1.0):
    """'North Sea / Dakhla' values of fn(r, site)."""
    return lambda P, r: f"{fn(r, 'off') * scale:.{digits}f} / {fn(r, 'on') * scale:.{digits}f}"


def _best_k(r, P):
    ok = [row for row in r["sens"] if row[2] >= -float(P["scurve.max_loss"]) - 1e-9]
    return min(ok, key=lambda row: row[4])


I_RHO = I("rho", src="site.rho")
I_D = I("D", src="rotor.D")
I_V1 = I("v1", "wind speed bins", lambda P, r: r["sites"]["off"]["v"], "m/s")
I_NH = I("N_h", "hours per year at v1, North Sea / Dakhla",
         lambda P, r: f"{r['sites']['off']['h'].sum():.0f} / {r['sites']['on']['h'].sum():.0f} h in total")
I_CPMAX = I("CP_max", "best electrical CP (Q4)", lambda P, r: r["cp"]["cpmax"])
I_VIN = I("v_in", src="rotor.v_in")
I_VOUT = I("v_out", src="rotor.v_out")
I_ETA = I("eta", src="rotor.eta")
I_PN = I("P_n", "nominal power chosen for the North Sea (Q8)", lambda P, r: r["rotor1"]["Pn"] / 1e6, "MW")
I_VN1 = I("v_n1", "rated speed of rotor-1 (Q11)", lambda P, r: r["rotor1"]["vn"], "m/s")

EQ_S = E("S = pi D^2 / 4", "S")
EQ_PN = E("P_n = 0.5 rho S v_n^3 CP_max", "P_n")
EQ_P = E("P = 0.5 rho S v1^3 CP_max", "P")
EQ_HPN = E("h_Pn = sum(N_h, v_n <= v1 <= v_out)", "h_Pn")
EQ_E = E("E = sum(P N_h, v_in <= v1 < v_n) + P_n h_Pn", "E")
EQ_LF = E("LF = E / (P_n x 8760)", "LF")
EQ_CPE = E("CP_elec = P / (0.5 rho S v1^3)", "CP_elec")
EQ_CPR = E("CP_rotor = CP_elec / eta", "CP_rotor")
EQ_CT = E("CT_new = 2 CP_rotor / (1 + sqrt(1 - CT_old))", "CT")
EQ_FX = E("F_x = CT x 0.5 rho S v1^2", "F_x")
DRAG_EQS = [EQ_CPE, EQ_CPR, EQ_CT, EQ_FX]

QUESTIONS = [
    Q(1, "Wind speed distribution", [
        Sub("Plot the wind speed distribution (h/year) against the wind speed for the two sites.",
            inputs=[I_V1, I_NH],
            eqs=[E("v_mean = sum(v1 N_h) / sum(N_h)", "v_mean")],
            results=[R("mean wind speed, North Sea / Dakhla", _both(lambda r, k: r["sites"][k]["vmean"]), "m/s",
                       sym="v_mean"),
                     R("most frequent speed, North Sea / Dakhla", _both(lambda r, k: r["sites"][k]["v_freq"], 0),
                       "m/s"),
                     R("hours in the files", _both(lambda r, k: r["sites"][k]["h"].sum(), 0), "h")],
            charts=["Q1 Wind speed distribution"],
            tables=["Q1-Q3 Wind and energy, North Sea", "Q1-Q3 Wind and energy, Dakhla"]),
    ]),
    Q(2, "Wind energy per unit area", [
        Sub("Plot the wind energy per unit area and per year (kWh/m2/year) against the wind speed.",
            inputs=[I_RHO, I_V1, I_NH],
            eqs=[E("e = 0.5 rho v1^3 N_h / 1000", "e")],
            results=[R("total, North Sea / Dakhla", _both(lambda r, k: r["sites"][k]["etot"], 0), "kWh/m2/year",
                       sym="e"),
                     R("ratio North Sea / Dakhla",
                       lambda P, r: r["sites"]["off"]["etot"] / r["sites"]["on"]["etot"])],
            charts=["Q2 Wind energy per m2 per year"],
            tables=["Q1-Q3 Wind and energy, North Sea", "Q1-Q3 Wind and energy, Dakhla"]),
        Sub("Are the most frequent speeds the most energetic? Why?",
            inputs=[I_V1, I_NH, I("e", "energy per speed bin (Q2.1)", lambda P, r: r["sites"]["off"]["e"],
                                   "kWh/m2/year")],
            eqs=[E("v_freq = argmax N_h", "v_freq"), E("v_en = argmax e", "v_en")],
            results=[R("most frequent, North Sea / Dakhla", _both(lambda r, k: r["sites"][k]["v_freq"], 0), "m/s",
                       sym="v_freq"),
                     R("most energetic, North Sea / Dakhla", _both(lambda r, k: r["sites"][k]["v_en"], 0), "m/s",
                       sym="v_en"),
                     R("why", lambda P, r: "e grows with v1^3: a few hours of strong wind carry more energy than "
                                          "many hours of light wind")],
            charts=["Q2 Wind energy per m2 per year"]),
    ]),
    Q(3, "Cumulated wind energy", [
        Sub("Plot the cumulated wind energy per unit area and per year against the wind speed.",
            inputs=[I_V1, I("e", "energy per speed bin (Q2)", lambda P, r: r["sites"]["off"]["e"], "kWh/m2/year")],
            eqs=[E("E_cum = sum(e, v <= v1)", "E_cum")],
            results=[R("total, North Sea / Dakhla", _both(lambda r, k: r["sites"][k]["etot"], 0), "kWh/m2/year",
                       sym="E_cum"),
                     R("share below cut-in, North Sea / Dakhla",
                       _both(lambda r, k: r["sites"][k]["e_below"] / r["sites"][k]["etot"], 2, 100), "%")],
            charts=["Q3 Cumulated wind energy"],
            tables=["Q1-Q3 Wind and energy, North Sea", "Q1-Q3 Wind and energy, Dakhla"]),
        Sub("Interest and drawback for a turbine installed in the North Sea.",
            inputs=[I("e", "energy per speed bin (Q2)", lambda P, r: r["sites"]["off"]["e"], "kWh/m2/year"), I_VOUT],
            eqs=[E("share_out = sum(e, v1 > v_out) / sum(e) x 100", "share_out")],
            results=[R("energy above cut-out (lost)",
                       lambda P, r: r["sites"]["off"]["e_above"] / r["sites"]["off"]["etot"] * 100, "%",
                       sym="share_out"),
                     R("interest", lambda P, r: "a lot of energy (about 3 times Dakhla)"),
                     R("drawback", lambda P, r: "the energy is spread over a wide speed range: no single rated "
                                               "speed captures it all")],
            charts=["Q3 Cumulated wind energy"]),
    ]),
    Q(4, "Power coefficient CP(lambda_R)", [
        Sub("Plot CP(lambda_R) of the D = 110 m variable speed rotor (Table 2).",
            inputs=[I("lambda_R", "tip speed ratios of Table 2", lambda P, r: r["cp"]["lam"]),
                    I("CP", "electrical CP of Table 2", lambda P, r: r["cp"]["cp"])],
            eqs=[E("CP_max = max CP(lambda_R)", "CP_max")],
            results=[R("CP_max", lambda P, r: r["cp"]["cpmax"], sym="CP_max"),
                     R("at lambda_opt", lambda P, r: r["cp"]["lam_opt"])],
            charts=["Q4 CP(lambda_R)"]),
    ]),
    Q(5, "Control below and above v_n", [
        Sub("Explain how CP is kept at CP_max below v_n and how P is kept at P_n above v_n.",
            inputs=[I("lambda_opt", "best tip speed ratio (Q4)", lambda P, r: r["cp"]["lam_opt"]), I_D, I_CPMAX,
                    I_RHO],
            eqs=[EQ_S, E("Omega = lambda_opt v1 / (D/2)", "Omega"), EQ_P],
            results=[R("below v_n", lambda P, r: "the rotor speed follows the wind (Omega ~ v1), so lambda_R stays "
                                                "at lambda_opt and CP = CP_max", sym="Omega"),
                     R("above v_n", lambda P, r: "the blades are pitched: alpha and CP fall so that P stays = P_n",
                       sym="P")],
            charts=["Q4 CP(lambda_R)", "Q11 Rotor-0 / rotor-1 power curves"]),
        Sub("Velocity triangle at a blade section from a low to a higher wind speed, in both parts of the curve.",
            inputs=[I("v1", "wind speed", lambda P, r: "low -> higher"), I("a", "induction factor", lambda P, r: 1 / 3),
                    I("Omega", "rotor speed", lambda P, r: "~ v1 below v_n, fixed above"), I("r", "radius of the "
                                                                                              "section",
                                                                                              lambda P, r: "0.3 R")],
            eqs=[E("tan(beta) = (1 - a) v1 / (Omega r)", "beta"), E("alpha = beta - beta_t", "alpha")],
            results=[R("below v_n", lambda P, r: "the triangle only grows: beta and alpha stay the same", sym="beta"),
                     R("above v_n", lambda P, r: "beta grows; the pitch keeps alpha low", sym="alpha")],
            charts=["Q5 Velocity triangles"]),
    ]),
    Q(6, "Load factor", [
        Sub("Explain the effect of an increase (or decrease) in v_n on E and on the load factor LF.",
            inputs=[I_RHO, I_D, I_CPMAX, I("v_n", "rated speed (varied)", lambda P, r: r["sweep"]["off"]["vn"], "m/s")],
            eqs=[EQ_S, EQ_PN, EQ_LF],
            results=[R("higher v_n", lambda P, r: "bigger generator (P_n ~ v_n^3): E rises less and less, LF falls",
                       sym="LF"),
                     R("lower v_n", lambda P, r: "smaller generator, often at full power: LF rises, E falls")],
            charts=["Q7 E_adim and LF (v_n)"]),
    ]),
    Q(7, "E, E_adim, LF and P_n against v_n", [
        Sub("Energy production E(v_n) in GWh/year, using the hours at nominal power h_Pn.",
            inputs=[I_RHO, I_D, I_CPMAX, I_VIN, I_VOUT, I_V1, I_NH,
                    I("v_n", "rated speeds tried", lambda P, r: r["sweep"]["off"]["vn"], "m/s")],
            eqs=[EQ_S, EQ_P, EQ_PN, EQ_HPN, EQ_E],
            results=[R("E_max, North Sea / Dakhla", _both(lambda r, k: r["sweep"][k]["E"].max(), 2, 1e-9), "GWh/year",
                       sym="E")],
            charts=["Q7 E(v_n)"],
            tables=["Q7 E, E_adim, LF, P_n vs v_n, North Sea", "Q7 E, E_adim, LF, P_n vs v_n, Dakhla"]),
        Sub("E_adim = E/E_max and LF(v_n), on the same figure for each site.",
            inputs=[I("E", "energy against v_n (Q7.1)", lambda P, r: r["sweep"]["off"]["E"] / 1e9, "GWh/year"),
                    I("P_n", "nominal power against v_n", lambda P, r: r["sweep"]["off"]["Pn"] / 1e6, "MW")],
            eqs=[E("E_adim = E / E_max", "E_adim"), EQ_LF],
            results=[R("v_n where LF = E_adim, North Sea", lambda P, r: float(r["sweep"]["off"]["vn"][int(np.argmin(
                np.abs(r["sweep"]["off"]["LF"] - r["sweep"]["off"]["Eadim"])))]), "m/s", sym="E_adim"),
                     R("v_n where LF = E_adim, Dakhla", lambda P, r: float(r["sweep"]["on"]["vn"][int(np.argmin(
                         np.abs(r["sweep"]["on"]["LF"] - r["sweep"]["on"]["Eadim"])))]), "m/s", sym="LF")],
            charts=["Q7 E_adim and LF (v_n)"],
            tables=["Q7 E, E_adim, LF, P_n vs v_n, North Sea", "Q7 E, E_adim, LF, P_n vs v_n, Dakhla"]),
        Sub("P_n(v_n) in MW.",
            inputs=[I_RHO, I_D, I_CPMAX, I("v_n", "rated speeds tried", lambda P, r: r["sweep"]["off"]["vn"], "m/s")],
            eqs=[EQ_S, EQ_PN],
            results=[R("P_n at v_n = 25 m/s", lambda P, r: r["sweep"]["off"]["Pn"][-1] / 1e6, "MW", sym="P_n"),
                     R("v_n reaching the largest turbine", lambda P, r: float(r["sweep"]["off"]["vn"][
                         np.searchsorted(r["sweep"]["off"]["Pn"], float(P["choice.pn_max"]) * 1e6)]), "m/s")],
            charts=["Q7 P_n(v_n)"]),
    ]),
    Q(8, "Choice of v_n", [
        Sub("Propose v_n for the 2 sites: highest E with a realistic load factor and P_n below the largest "
            "commercial turbine.",
            inputs=[I("LF_off", src="choice.lf_off"), I("LF_on", src="choice.lf_on"),
                    I("P_max", src="choice.pn_max"),
                    I("E", "E, LF, P_n against v_n (Q7)", lambda P, r: "tables of Q7")],
            eqs=[E("vn_off = argmax E, LF >= LF_off, P_n <= P_max", "vn_off"),
                 E("vn_on = argmax E, LF >= LF_on, P_n <= P_max", "vn_on")],
            results=[R("v_n North Sea", lambda P, r: r["choice"]["off"]["vn"], "m/s", sym="vn_off"),
                     R("v_n Dakhla", lambda P, r: r["choice"]["on"]["vn"], "m/s", sym="vn_on"),
                     R("P_n, North Sea / Dakhla", _both(lambda r, k: r["choice"][k]["Pn"], 2, 1e-6), "MW"),
                     R("LF, North Sea / Dakhla", _both(lambda r, k: r["choice"][k]["LF"], 1, 100), "%")],
            charts=["Q7 E(v_n)", "Q7 E_adim and LF (v_n)", "Q7 P_n(v_n)"],
            tables=["Q9 Summary of the chosen v_n"]),
    ]),
    Q(9, "Rotor speed and summary table", [
        Sub("Rotor speed at the nominal wind speed (rpm) and the summary table of both sites.",
            inputs=[I("lambda_opt", "best tip speed ratio (Q4)", lambda P, r: r["cp"]["lam_opt"]), I_D,
                    I("v_n", "chosen v_n, North Sea / Dakhla", _both(lambda r, k: r["choice"][k]["vn"], 0), "m/s")],
            eqs=[E("Omega = lambda_opt v_n / (D/2) x 60 / (2 pi)", "Omega")],
            results=[R("Omega, North Sea / Dakhla", _both(lambda r, k: r["choice"][k]["omega"]), "rpm", sym="Omega"),
                     R("E, North Sea / Dakhla", _both(lambda r, k: r["choice"][k]["E"], 2, 1e-9), "GWh/year"),
                     R("E_adim, North Sea / Dakhla", _both(lambda r, k: r["choice"][k]["Eadim"], 3))],
            tables=["Q9 Summary of the chosen v_n"]),
    ]),
    Q(10, "Rotor-1: qualitative effect", [
        Sub("Without calculation: effect of going from rotor-0 (v_n) to rotor-1 (v_n' < v_n, same P_n) on E and LF.",
            inputs=[I("P_n", "kept from rotor-0", lambda P, r: r["rotor1"]["Pn"] / 1e6, "MW"),
                    I("v_n1", "lower rated speed", lambda P, r: "< v_n")],
            eqs=[E("S_1 = P_n / (0.5 rho v_n1^3 CP_max)", "S_1")],
            results=[R("swept area", lambda P, r: "larger (S ~ 1 / v_n'^3)", sym="S_1"),
                     R("E and LF", lambda P, r: "both rise: P_n is reached at lower winds, which blow more often")]),
    ]),
    Q(11, "Rotor-1 at the same P_n", [
        Sub("Choose an integer v_n' giving a diameter D' comparable to the largest commercial turbines.",
            inputs=[I_PN, I_RHO, I_CPMAX, I("v_n1", src="rotor1.vn1"), I("D_max", src="rotor1.d_max")],
            eqs=[E("D_1 = sqrt(8 P_n / (rho pi CP_max v_n1^3))", "D_1")],
            results=[R("v_n'", lambda P, r: r["rotor1"]["vn"], "m/s"),
                     R("D'", lambda P, r: r["rotor1"]["D"], "m", sym="D_1"),
                     R("D' / D", lambda P, r: r["rotor1"]["D"] / P["rotor.D"])],
            tables=["Q11 Rotor-1 candidates (same P_n)"]),
        Sub("Plot the rotor-0 and rotor-1 power curves on the same graph.",
            inputs=[I_PN, I_RHO, I_CPMAX, I("D_1", "rotor-1 diameter", lambda P, r: r["rotor1"]["D"], "m"), I_D],
            eqs=[E("P_0 = min(0.5 rho pi D^2/4 v1^3 CP_max, P_n)", "P_0"),
                 E("P_1 = min(0.5 rho pi D_1^2/4 v1^3 CP_max, P_n)", "P_1")],
            results=[R("rated speeds rotor-0 / rotor-1",
                       lambda P, r: f"{r['rotor1']['vn0']:g} / {r['rotor1']['vn']:g}", "m/s", sym="P_1")],
            charts=["Q11 Rotor-0 / rotor-1 power curves"]),
        Sub("New production E' and load factor LF', with their percentage increase.",
            inputs=[I("P_1", "rotor-1 power curve", lambda P, r: "Q11.2"), I_NH, I_PN],
            eqs=[E("E_1 = sum(P_1 N_h)", "E_1"), E("LF_1 = E_1 / (P_n x 8760)", "LF_1"),
                 E("Delta E = (E_1 / E_0 - 1) x 100", "Delta E")],
            results=[R("E'", lambda P, r: r["rotor1"]["E"] / 1e9, "GWh/year", sym="E_1"),
                     R("LF'", lambda P, r: r["rotor1"]["LF"] * 100, "%", sym="LF_1"),
                     R("increase of E and LF", lambda P, r: (r["rotor1"]["E"] / r["rotor1"]["E0"] - 1) * 100, "%",
                       sym="Delta E")],
            tables=["Q11 Rotor-0 / rotor-1"]),
    ]),
    Q(12, "Rotor drag F_x", [
        Sub("CP_rotor from the electrical CP and CT by iteration (Table 3), for each v1.",
            inputs=[I("P", "power curve of the rotor", lambda P, r: r["drag"]["p1"] / 1e6, "MW"), I_RHO,
                    I("S", "swept area", lambda P, r: f"{np.pi * P['rotor.D'] ** 2 / 4:.0f} / {r['rotor1']['S']:.0f}",
                      "m2"), I_V1, I_ETA, I("n_iter", src="drag.n_iter")],
            eqs=[EQ_CPE, EQ_CPR, EQ_CT],
            results=[R("CP_rotor below v_n", lambda P, r: r["cp"]["cpmax"] / P["rotor.eta"], sym="CP_rotor"),
                     R("converged CT below v_n", lambda P, r: float(r["tables"]["Q12 Drag table rotor-0"][1][0][-2]), sym="CT")],
            tables=["Q12 Drag table rotor-0", "Q12 Drag table rotor-1"]),
        Sub("Plot F_x(v1) in N for rotor-0 and rotor-1 and comment.",
            inputs=[I("CT", "converged thrust coefficient (Q12.1)", lambda P, r: "Table 3"), I_RHO, I_V1,
                    I("S", "swept area rotor-0 / rotor-1",
                      lambda P, r: f"{np.pi * P['rotor.D'] ** 2 / 4:.0f} / {r['rotor1']['S']:.0f}", "m2")],
            eqs=[EQ_FX],
            results=[R("F_x,max rotor-0", lambda P, r: r["drag"]["fx0"].max() / 1e3, "kN", sym="F_x"),
                     R("F_x,max rotor-1", lambda P, r: r["drag"]["fx1"].max() / 1e3, "kN"),
                     R("ratio", lambda P, r: r["drag"]["fx1"].max() / r["drag"]["fx0"].max())],
            charts=["Q12/Q14 Rotor drag F_x(v1)"],
            tables=["Q12 Drag table rotor-0", "Q12 Drag table rotor-1"]),
    ]),
    Q(13, "S-shape power curve (rotor-2)", [
        Sub("Calculate the rotor-2 power in [v_n' - 3, v_n' + 3] with Table 4.",
            inputs=[I_VN1, I("h", src="scurve.half"), I_PN, I("coef", "line 3 of Table 4",
                                                               lambda P, r: [row[1] for row in P.tables["s_coef"]["rows"]]),
                    I("k", src="scurve.scale")],
            eqs=[E("v_min = v_n1 - h", "v_min"), E("P_min = P_1(v_min)", "P_min"),
                 E("P_2 = P_1 - k x coef x (P_n - P_min)", "P_2")],
            results=[R("v_min", lambda P, r: r["rotor2"]["vmin"], "m/s", sym="v_min"),
                     R("P_min", lambda P, r: r["rotor2"]["pmin"] / 1e6, "MW", sym="P_min"),
                     R("P_2 at v_n'", lambda P, r: float(np.interp(r["rotor1"]["vn"], r["rotor2"]["vk"],
                                                                     r["rotor2"]["p2k"])) / 1e6, "MW", sym="P_2")],
            tables=["Q13 Table 4 S-curve"]),
        Sub("Plot the rotor-1 and rotor-2 power curves.",
            inputs=[I("P_1", "rotor-1 power curve", lambda P, r: "Q11"), I("P_2", "rotor-2 points (Q13.1)",
                                                                             lambda P, r: r["rotor2"]["p2k"] / 1e6,
                                                                             "MW")],
            eqs=[E("P(v1) = interp(v1, v_k, P_2)", "P")],
            results=[R("largest power cut", lambda P, r: float(np.max(np.interp(r["rotor2"]["vk"],
                       r["rotor2"]["vfine"], r["rotor2"]["pfine1"]) - r["rotor2"]["p2k"])) / 1e6, "MW", sym="P")],
            charts=["Q13 S-shape power curve"], tables=["Q13 Table 4 S-curve"]),
    ]),
    Q(14, "Drag of the three rotors", [
        Sub("Calculate F_x(v1) for rotor-2 and plot F_x of the 3 rotors on the same graph.",
            inputs=[I("P_2", "rotor-2 power curve (Q13)", lambda P, r: r["drag"]["p2"] / 1e6, "MW"), I_RHO,
                    I("S", "swept area of rotor-1 and 2", lambda P, r: r["rotor1"]["S"], "m2"), I_V1, I_ETA],
            eqs=DRAG_EQS,
            results=[R("F_x,max rotor-0 / 1 / 2", lambda P, r: " / ".join(
                f"{r['drag'][k].max() / 1e3:.0f}" for k in ("fx0", "fx1", "fx2")), "kN", sym="F_x")],
            charts=["Q12/Q14 Rotor drag F_x(v1)"], tables=["Q14 Drag table rotor-2"]),
        Sub("Adapt the coefficients of Table 4 to lower F_x,max without losing too much power.",
            inputs=[I("k", src="scurve.scale"), I("loss_max", src="scurve.max_loss")],
            eqs=[E("P_2 = P_1 - k x coef x (P_n - P_min)", "P_2"), EQ_FX],
            results=[R("best k with a loss <= the accepted one", lambda P, r: _best_k(r, P)[0], sym="P_2"),
                     R("its F_x,max change", lambda P, r: _best_k(r, P)[4], "%", sym="F_x"),
                     R("its energy change", lambda P, r: _best_k(r, P)[2], "%")],
            charts=["Q14 S curve sensitivity", "Q12/Q14 Rotor drag F_x(v1)"],
            tables=["Q14 S-curve sensitivity (scale of the coefficients)"]),
    ]),
    Q(15, "Rotor-1 / rotor-2 comparison", [
        Sub("Calculate E, LF and F_x,max of rotor-2, fill Table 5 and comment on the S-shape power curve.",
            inputs=[I("P_2", "rotor-2 power curve", lambda P, r: "Q13"), I_NH, I_PN,
                    I("F_x", "rotor drag (Q14)", lambda P, r: r["drag"]["fx2"] / 1e3, "kN")],
            eqs=[E("E_2 = sum(P_2 N_h)", "E_2"), E("LF_2 = E_2 / (P_n x 8760)", "LF_2"),
                 E("Delta = (X_2 / X_1 - 1) x 100", "Delta")],
            results=[R("E rotor-1 / rotor-2", lambda P, r: f"{r['rotor1']['E'] / 1e9:.2f} / {r['rotor2']['E'] / 1e9:.2f}",
                       "GWh/year", sym="E_2"),
                     R("LF rotor-1 / rotor-2", lambda P, r: f"{r['rotor1']['LF'] * 100:.1f} / "
                                                            f"{r['rotor2']['LF'] * 100:.1f}", "%", sym="LF_2"),
                     R("difference E / F_x,max", lambda P, r: f"{(r['rotor2']['E'] / r['rotor1']['E'] - 1) * 100:.2f}"
                       f" / {(r['drag']['fx2'].max() / r['drag']['fx1'].max() - 1) * 100:.2f}", "%", sym="Delta")],
            charts=["Q13 S-shape power curve", "Q12/Q14 Rotor drag F_x(v1)"],
            tables=["Q15 Table 5 rotor-1 / rotor-2"]),
    ]),
]
