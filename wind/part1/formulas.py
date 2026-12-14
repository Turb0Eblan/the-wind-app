"""All formulas used in Part 1, for the Formulas page.
FORMULAS = [(section, [(name, formula, meaning, source), ...]), ...]; formulas use the
plain-text syntax of core.mathfmt (typeset on the page)."""
NOTES = "EMR lecture notes (P.-L. Delafin), ch. 3"

FORMULAS = [
    ("Airfoil (Q1-Q4)", [
        ("Lift-to-drag ratio", "LDR = CL / CD", "quality of the airfoil at an angle of attack alpha", "Q1"),
        ("Best lift-to-drag angle", "alpha_opt = argmax CL/CD", "searched for 0 < alpha <= 25 deg", "Q3"),
        ("Stall angle", "alpha_stall = argmax CL", "first maximum of CL: beyond it the flow separates", "Q2"),
    ]),
    ("Blade elements (Q5)", [
        ("Centre of element i", "r_i/R = r_start + (i - 0.5) x dr",
         "r_start = 0.15, dr = 0.05, i = 1 ... 17", "Q5"),
        ("Local speed ratio", "lambda = lambda_R x r/R", "lambda_R = omega R / v1 (tip speed ratio)", NOTES + ", Eq. 36"),
    ]),
    ("Angles (Q6)", [
        ("Axial speed at the rotor", "v = (1 - a) v1", "a = axial induction factor", NOTES + ", Eq. 35"),
        ("Flow angle", "tan(beta) = (1 - a) / lambda", "angle between W and the plane of rotation",
         NOTES + ", Eq. 35"),
        ("Flow angle with a = 1/3", "tan(beta) = 2 / (3 lambda)", "", NOTES + ", Eq. 37"),
        ("Twist angle", "beta_t = beta - alpha", "angle between the chord and the plane of rotation",
         NOTES + ", Eq. 34"),
        ("Relative speed", "W^2 = v1^2 ((1 - a)^2 + lambda^2)", "W = v / sin(beta)", NOTES + ", Eq. 40, 50"),
        ("Drag angle", "tan(epsilon) = CD / CL", "", NOTES + ", Eq. 46"),
    ]),
    ("Chord (Q6-Q9)", [
        ("Thrust on an annulus (momentum)", "dF_x = 2 pi r dr 0.5 rho v1^2 4 a (1 - a)", "CT = 4a(1 - a)",
         NOTES + ", Eq. 39"),
        ("Thrust on N blade elements", "dF_x = N 0.5 rho W^2 CL c dr cos(beta - epsilon) / cos(epsilon)",
         "equal to the line above -> chord", NOTES + ", Eq. 44"),
        ("Chord", "c/R = 8 pi r/R a (1 - a) / (N CL) x 1 / ((lambda + (1 - a) CD/CL) sqrt(lambda^2 + (1 - a)^2))",
         "general a", NOTES + ", Eq. 47"),
        ("Chord with a = 1/3", "c/R = 16 pi (r/R) / (9 N CL (lambda + 2/3 CD/CL) sqrt(lambda^2 + 4/9))", "",
         NOTES + ", Eq. 48"),
        ("Design TSR from a measured chord", "c(r_d, lambda_R) = c_measured",
         "solved for lambda_R by bisection (the chord falls when lambda_R rises)", "Q8, Q9"),
    ]),
    ("Blade surface (Q10)", [
        ("Projection of an element on the rotor plane", "dS_B = c dr cos(beta_t)", "", "Q10"),
        ("Blade surface over disk surface", "S_B/S_D = N/pi x sum(c_i/R x Delta(r_i/R) x cos(beta_t,i))",
         "S_D = pi R^2, Delta(r/R) = 0.05", "Q10"),
    ]),
    ("Rotor coefficients (Q11-Q12)", [
        ("Tangential force", "dF_theta = N 0.5 rho W^2 c dr (CL sin(beta) - CD cos(beta))", "", NOTES + ", Eq. 50"),
        ("Axial force", "dF_x = N 0.5 rho W^2 c dr (CL cos(beta) + CD sin(beta))", "", NOTES + ", Eq. 53"),
        ("Torque coefficient",
         "CM = N/pi x Delta(r/R) x sum(((1 - a)^2 + lambda_i^2) c_i/R r_i/R (CL sin(beta_i) - CD cos(beta_i)))",
         "CM = M / (0.5 rho A v1^2 R)", NOTES + ", Eq. 51"),
        ("Thrust coefficient",
         "CT = N/pi x Delta(r/R) x sum(((1 - a)^2 + lambda_i^2) c_i/R (CL cos(beta_i) + CD sin(beta_i)))",
         "CT = F_x / (0.5 rho A v1^2)", NOTES + ", Eq. 54"),
        ("Power coefficient", "CP = CM x lambda_R", "CP = P / (0.5 rho A v1^3)", NOTES + ", Eq. 55"),
        ("Check: momentum thrust on the blade span", "CT = 4a(1 - a)(1 - r_start^2)",
         "the blade CT must give the same value", "app check"),
        ("Ideal CP without drag on the same span", "CP = 4a(1 - a)^2 (1 - r_start^2)", "Betz limit 16/27 for a = 1/3",
         NOTES + ", ch. 1"),
    ]),
    ("Power curve (V90 size)", [
        ("Swept area", "A = pi R^2", "", ""),
        ("Power below rated", "P = 0.5 rho A CP v1^3", "", NOTES + ", Fig. 22"),
        ("Rated wind speed", "v_r = (P_n / (0.5 rho A CP))^(1/3)", "", ""),
        ("Rotor speed", "omega = lambda_R v1 / R", "rpm = omega x 60 / (2 pi)", ""),
        ("Rotor thrust", "F_x = CT x 0.5 rho A v1^2", "", ""),
        ("Reynolds number", "Re = W c / nu", "nu = kinematic viscosity of air", ""),
    ]),
]

SYMBOLS = [
    ("N", "number of blades"), ("R", "rotor radius (m)"), ("r", "radius of a blade section (m)"),
    ("c", "chord (m)"), ("a", "axial induction factor"), ("v1", "upstream wind speed (m/s)"),
    ("v", "wind speed at the rotor (m/s)"), ("W", "relative speed seen by the blade section (m/s)"),
    ("omega", "rotor speed (rad/s)"), ("lambda_R", "tip speed ratio omega R / v1"),
    ("lambda", "local speed ratio omega r / v1"), ("alpha", "angle of attack"), ("beta", "flow angle"),
    ("beta_t", "twist angle"), ("CL, CD", "lift and drag coefficients"), ("CT, CM, CP", "thrust, torque, power "
     "coefficients"), ("S_B, S_D", "projected blade surface, rotor disk surface"), ("rho", "air density (kg/m3)"),
]
