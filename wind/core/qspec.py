"""Building blocks of the question view (Report page).

A part lists its questions in wind/partN/questions.py:

    QUESTIONS = [Q(1, "title", [Sub("what is asked", inputs=[I(...)], eqs=[E(...)], results=[R(...)],
                                     charts=[...], tables=[...])]), ...]

I  input of the subquestion  -> square in the relationship chart
E  equation "out = ..."      -> rectangle; the symbols it uses are found in its text
R  result                    -> circle when it carries the symbol of an equation output
Values are read from the calculation result r and its inputs P = r["params"]."""
import numpy as np

from .calc import fmt


def I(sym, label=None, src=None, unit=None):
    """src: an input key such as 'rotor.N' (label and unit come from the inputs) or fn(P, r)."""
    return dict(sym=sym, label=label, src=src, unit=unit)


def E(formula, out):
    return dict(formula=formula, out=out)


def R(label, fn, unit="", sym=None):
    return dict(label=label, fn=fn, unit=unit, sym=sym)


def Sub(text, inputs=(), eqs=(), results=(), charts=(), tables=()):
    return dict(text=text, inputs=list(inputs), eqs=list(eqs), results=list(results),
                charts=list(charts), tables=list(tables))


def Q(num, title, subs):
    return dict(num=num, title=title, subs=subs)


def show(v, unit=""):
    """Value as short text: arrays become 'min ... max (n values)'."""
    if v is None:
        return "-"
    if isinstance(v, str):
        return v
    if isinstance(v, (list, tuple, np.ndarray)):
        a = np.asarray(v, dtype=float).ravel()
        if a.size == 0:
            return "-"
        if a.size <= 3:
            s = ", ".join(fmt(x) for x in a)
        else:
            s = f"{fmt(np.nanmin(a))} ... {fmt(np.nanmax(a))}  ({a.size} values)"
        return s + (" " + unit if unit else "")
    return fmt(v) + (" " + unit if unit else "")


def input_value(it, P, r):
    """(label, value, unit) of an input, never raises."""
    src, label, unit = it["src"], it["label"], it["unit"]
    try:
        if isinstance(src, str):
            lab, u = P.label(src)
            return label or lab, P[src], unit if unit is not None else u
        return label or it["sym"], (src(P, r) if src else None), unit or ""
    except Exception as e:                       # a wrong spec must not break the page
        return label or it["sym"], f"? ({e})", ""


def result_value(it, P, r):
    try:
        return it["fn"](P, r)
    except Exception as e:
        return f"? ({e})"


def q_label(q):
    return f"Q{q['num']}" if isinstance(q["num"], int) else str(q["num"])


def comment_name(q, s):
    """Comment file of subquestion s (0-based) of question q: Q1-1.txt, Q12-2.txt, Extra-1.txt."""
    return f"{q_label(q)}-{s + 1}.txt"
