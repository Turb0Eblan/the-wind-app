# Wind App: blade design and TSR effect on CP (BE Wind Energy, part 1)

Start: double-click `Start Wind App.command`. The first start creates `~/.venvs/wind-dg` and installs numpy and matplotlib.
You can also run `python main.py` in any environment that has numpy and matplotlib.

Task: `../Project 1 - aerodynamic blade design/BE1_Rotor_Design.pdf`. Formulas: EMR lecture notes, chapter 3 (equation numbers are quoted in the log).

## Pages
- **Inputs**: every scalar input with its unit and source (rotor, design point, lambda_R sweep, Q12, Q8/Q9 measured chords, V90 power curve), plus the reference table of typical TSR (from CPcures_WindTurbines.png).
  To edit a value, double-click it. Edited values are shown in blue. You can save or load the inputs as JSON, or reset them to the task values.
- **Airfoil data**: the full CL and CD tables (alpha x Re) from the course files. On this page you can:
  - edit any cell;
  - add or delete angle rows;
  - import another polar file (.txt);
  - choose the Reynolds column that is used.
  A live plot sits next to the tables.
- **Tables**:
  - all results: polar at the chosen Re, Q4 stall / best L/D, the Q6 blade table for each lambda_R (r/R, lambda_i, beta, alpha, beta_t, CL, CD, c/R, c in m, and the CM/CT terms);
  - summary of S_B/S_D, CT, CM, CP over lambda_R;
  - the Q12 tables and the power curve.
  Use *Export CSV* for one table. *Export everything* writes all tables as CSV, all charts as PNG, the log and the inputs.
- **Charts**: Q1 polars (0-25 and 0-180 deg), Q7 chord (orthonormal) and blade planforms to scale, twist, Q8/Q9 TSR matching, Q10 S_B/S_D (log-log), Q11 CP/CT/CM, the effect of L/D on CP, Q12a/b and the power curve.
- **Report**: the calculation log, section by section, with typeset formulas, the values put into them and the results, plus a list of all inputs of the calculation.

By default the app recalculates after every change. The calculation takes about 20 ms.

## Method
- r_d,i = 0.15 + (i - 0.5) x 0.05, for i = 1..17.
- lambda_i = r_d,i x lambda_R.
- beta = atan((1 - a) / lambda_i), and beta_t = beta - alpha.
- c/R (Eq. 47) = 8 pi r/R a(1-a) / (N CL) / ((lambda + (1-a) CD/CL) sqrt(lambda^2 + (1-a)^2)).
- CM and CT come from Eq. 51 and Eq. 54, and CP = CM x lambda_R.
- S_B/S_D = N/pi sum(c_i Delta(r/R) cos beta_t,i).
- Check: the blade-element CT must equal 4a(1-a)(1 - 0.15^2) = 0.869, because the chord is derived from that momentum balance.
- Q8/Q9: lambda_R is solved by bisection so that c/R at the chosen r/R equals the chord measured on the photo.
  The measured values (Inputs -> Q8 / Q9) are estimates. Measure them on the figures and enter your own.

## Folders
- `wind/` - the application code (`params.py` inputs, `engine.py` calculation, `charts.py`, `ui_*.py` interface)
- `data/` - NACA 0018 polars CL / CD (course files)

## Authors
DG wind turbine project, Ense3:
- Artur Nam ([@Turb0Eblan](https://github.com/Turb0Eblan))
- Thinh Tran ([@tltthinh](https://github.com/tltthinh))
