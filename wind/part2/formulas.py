"""All formulas used in Part 2, for the Formulas page.
FORMULAS = [(section, [(name, formula, meaning, source), ...]), ...]; formulas use the
plain-text syntax of core.mathfmt (typeset on the page)."""
TASK = "BE2_Energy_Yield_SGB.pdf"

FORMULAS = [
    ("Wind potential (Q1-Q3)", [
        ("Mean wind speed", "v_mean = sum(v1 N_h) / sum(N_h)", "N_h = hours per year at speed v1", ""),
        ("Wind energy per unit area in a speed bin", "e(v1) = 0.5 rho v1^3 N_h / 1000",
         "kWh/m2/year; grows with v1^3, so strong winds carry more energy than frequent ones", TASK + " Q2"),
        ("Cumulated wind energy", "E_cum(v1) = sum(e(v), v <= v1)", "", TASK + " Q3"),
    ]),
    ("Power curve and rated speed (Q4-Q7)", [
        ("Swept area", "S = pi D^2 / 4", "D = 110 m for rotor-0", TASK + " Q4"),
        ("Best power coefficient", "CP_max = max CP(lambda_R)", "kept below v_n by the variable speed control",
         TASK + " Table 2"),
        ("Power below v_n", "P = 0.5 rho S v1^3 CP_max", "v_in <= v1 < v_n", TASK + " Fig. 1"),
        ("Nominal power", "P_n = 0.5 rho S v_n^3 CP_max", "P = P_n for v_n <= v1 <= v_out", TASK + " Fig. 1"),
        ("Hours at nominal power", "h_Pn(v_n) = sum(N_h, v_n <= v1 <= v_out)", "", TASK + " Q7"),
        ("Annual energy", "E = sum(0.5 rho S v1^3 CP_max N_h, v_in <= v1 < v_n) + P_n h_Pn", "", TASK + " Q7"),
        ("Normalised energy", "E_adim = E / E_max", "E_max = E(v_n = v_out)", TASK + " Q7"),
        ("Load factor", "LF = E / (P_n x 365 x 24)", "", TASK + " Q6"),
        ("Rotor speed at v_n", "Omega = lambda_opt v_n / R x 60 / (2 pi)", "rpm; lambda_opt at CP_max", TASK + " Q9"),
    ]),
    ("Choice of v_n (Q8)", [
        ("Rule used with v_n = auto", "v_n = argmax E, LF >= LF_target, P_n <= P_n,max",
         "LF_target and P_n,max come from the internet search (Inputs)", TASK + " Q8"),
    ]),
    ("Larger rotor at the same P_n (Q10-Q11)", [
        ("Same nominal power with a lower v_n'", "0.5 rho S_1 v_n1^3 CP_max = P_n", "S_1, v_n1 = area and rated speed of rotor-1", TASK + " Fig. 2"),
        ("Rotor-1 diameter", "D_1 = sqrt(8 P_n / (rho pi CP_max v_n1^3))", "", TASK + " Q11"),
        ("Increase of energy", "Delta E = (E_1 / E_0 - 1) x 100", "%, rotor-1 against rotor-0", TASK + " Q11"),
        ("Increase of load factor", "Delta LF = (LF_1 / LF_0 - 1) x 100", "same as Delta E, because P_n is the same",
         TASK + " Q11"),
    ]),
    ("Rotor drag (Q12, Q14)", [
        ("Electrical power coefficient", "CP_elec = P / (0.5 rho S v1^3)", "", TASK + " Q12"),
        ("Aerodynamic power coefficient", "CP_rotor = CP_elec / eta", "eta = P_elec / P_rotor = 0.9", TASK + " Q12"),
        ("Betz theory", "CT = 4a(1 - a),  CP = 4a(1 - a)^2", "", TASK + " Q12"),
        ("Induction from CT", "a = 0.5 (1 - sqrt(1 - CT))", "", TASK + " Q12"),
        ("Ratio CP / CT", "CP/CT = 1 - a = 0.5 (1 + sqrt(1 - CT))", "", TASK + " Q12"),
        ("CT from CP, iterated", "CT_new = 2 CP / (1 + sqrt(1 - CT_old))",
         "start with CT_old = 0, i.e. CT = CP, and repeat 10 times", TASK + " Eq. 1"),
        ("Rotor drag", "F_x = CT x 0.5 rho S v1^2", "", TASK + " Q12"),
    ]),
    ("S-shape power curve (Q13-Q15)", [
        ("S range", "v_min = v_n1 - 3,  v_max = v_n1 + 3", "", TASK + " Q13"),
        ("Power at the start of the range", "P_min = P_1(v_min)", "", TASK + " Table 4"),
        ("Table 4, line 3", "(P_1 - P) / (P_n - P_min) = coef", "coef = 0, 0.03, 0.12, 0.3, 0.12, 0.03, 0",
         TASK + " Table 4"),
        ("Rotor-2 power (line 5)", "P = P_1 - k x coef x (P_n - P_min)",
         "k = scale of the coefficients (1 = Table 4)", TASK + " Table 4"),
        ("Rotor-2 energy and load factor", "E_2 = sum(P_2(v1) N_h),  LF_2 = E_2 / (P_n x 8760)", "", TASK + " Q15"),
        ("Difference with rotor-1", "Delta = (X_2 / X_1 - 1) x 100", "%, with X = E, LF or F_x,max", TASK + " Table 5"),
    ]),
]

SYMBOLS = [
    ("v1", "wind speed (m/s)"), ("N_h", "hours per year at a wind speed"), ("rho", "air density = 1.2 kg/m3"),
    ("D, S", "rotor diameter (m), swept area (m2)"), ("v_n", "nominal (rated) wind speed"), ("v_in, v_out", "cut-in and cut-out wind speeds"),
    ("P_1, P_2", "power of rotor-1 and rotor-2"),
    ("P_n", "nominal power"), ("CP", "power coefficient"), ("CT", "thrust coefficient"),
    ("a", "axial induction factor"), ("E", "annual energy (GWh/year)"), ("LF", "load factor"),
    ("eta", "global mechanical and electrical efficiency"), ("F_x", "rotor drag (thrust) (N)"),
    ("rotor-0 / 1 / 2", "D = 110 m / larger D' at the same P_n / rotor-1 with the S power curve"),
]
