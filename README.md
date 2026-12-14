# Wind App: BE Wind Energy, parts 1 and 2

- **Part 1 - Blade design**: NACA 0018 blade, chord and twist, CT/CM/CP against the tip speed ratio (BE1_Rotor_Design.pdf).
- **Part 2 - Annual energy yield**: North Sea and Dakhla sites (BE2_Energy_Yield_SGB.pdf). It covers:
  - wind potential;
  - choice of the rated speed v_n (E, E_adim, LF, P_n);
  - larger rotor at the same P_n (rotor-1);
  - rotor drag F_x computed with the iterated Betz CT;
  - S-shape power curve (rotor-2).

The part is chosen in the selector at the top left.

## Report page
- **Top bar:** the Question button, the Subquestion button, and Go. Go recalculates with the current inputs and reads the comments again.
- **Left section (30 %):**
  - Inputs: every input of the subquestion with its value. The coloured symbols match the chart.
  - Equations: the raw equations, typeset.
  - Results.
  - Comments: read from `wind/ui/comments/<part>/Q<question>-<subquestion>.txt`, for example `part1/Q1-1.txt`. Lines starting with `#` are not shown. The "Open comment file" button opens the file.
- **Dynamic relationship chart (top right):**
  - Inputs are squares, each with its own colour.
  - Equations are rectangles; every input appears in the colour of its square.
  - Results are black circles.
  - Dashed arrows show which input feeds which equation and which result feeds the next equation. They move, and can be stopped with the "Moving arrows" box.
  - Hovering a shape shows its description.
- **Plots and graphs (bottom right):**
  - The preset charts of the subquestion, or "Custom X / Y": any result or input table, with any two numeric columns.
  - "Export PNG" saves the image. "Export CSV" saves the plotted data as axes, series, x, y.
- **Changing the questions:** they are declared in `wind/partN/questions.py` with I (input), E (equation), R (result), and the chart and table names (see `wind/core/qspec.py`).

## Look
- Light ground, inset cards, pill buttons; colour is kept for status and for the variables of the chart.
- Fonts: Host Grotesk for display, Instrument Sans for body (SIL Open Font License).
  - The font files are in `wind/ui/assets/fonts` and are registered for the app process only; nothing is installed.
  - Without them the app falls back to Helvetica Neue / Segoe UI.
- Styles are in `wind/ui/theme.py`. Each part has its own inputs, tables, charts, report and a Formulas page that lists every formula used, with its meaning and source. The inputs of both parts are kept between sessions.

## Part 2 in short
- **II.1**: e = 0.5 rho v^3 N_h for each speed bin, and the cumulated energy.
- **II.2**: P_n = 0.5 rho S v_n^3 CP_max, E = sum(P N_h), E_adim = E / E(v_cut-out) and LF = E / (P_n 8760), for v_n from 4 to 25 m/s.
- **Q8**: with v_n set to "auto", the app takes the highest E that still has LF >= the target and P_n <= the largest commercial turbine.
  The targets and the limits come from your own internet search: enter them in Inputs. A number can be entered instead of "auto".
- **Q11**: D' = sqrt(8 P_n / (rho pi CP_max v_n'^3)). With "auto", v_n' is the smallest integer that gives D' <= D' max.
- **Q12**: CP_rotor = CP_elec / 0.9, then CT_i = 2 CP / (1 + sqrt(1 - CT_(i-1))) for 10 iterations, and F_x = CT 0.5 rho S v^2.
- **Q13-Q15**: P = P_rotor-1 - k coef (P_n - P_min) on [v_n' - 3, v_n' + 3].
  The coefficients (Table 4) can be edited. The table "S-curve sensitivity" shows E and F_x,max for k = 0 to 3.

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
- `wind/core/` - shared code: inputs container (`params.py`), calculation log (`calc.py`), formula typesetting (`mathfmt.py`)
- `wind/part1/`, `wind/part2/` - one folder per part:
  - `params.py`: the inputs with their sources;
  - `engine.py`: the calculation;
  - `charts.py`: the charts;
  - `formulas.py`: every formula used, with meaning and source (Formulas page);
  - `questions.py`: questions and subquestions for the Report page;
  - `__init__.py`: what the interface shows for this part.
- `wind/ui/` - the interface, one file per page:
  - `app.py`: main window and part selector;
  - `page_inputs.py`, `page_airfoil.py` (Part 1 only), `page_tables.py`, `page_charts.py`, `page_report.py`, `page_formulas.py`;
  - `relchart.py`: the relationship chart; `theme.py`: colours, fonts and buttons;
  - `comments/`: one comment file per subquestion;
  - `widgets.py`: shared tables, plots and editing helpers;
  - `export.py`: export of CSV, PNG and the log.
- `data/part1/` - NACA 0018 polars CL / CD; `data/part2/` - wind speed distributions (course files)

To add a part:
1. Create `wind/partN/` with the same six files.
2. Add it to `PARTS` in `wind/ui/app.py`.

## Authors
DG wind turbine project, Ense3:
- Artur Nam ([@Turb0Eblan](https://github.com/Turb0Eblan))
- Thinh Tran ([@tltthinh](https://github.com/tltthinh))
