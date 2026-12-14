"""Calculation log (every step keeps its formula) and number formatting."""


class Log:
    """Ordered list of calculation steps, shown on the Report page so every
    value can be followed back to its formula and inputs."""

    def __init__(self):
        self.steps = []

    def add(self, tag, title, formula="", value=None, unit="", status="", note=""):
        self.steps.append(dict(tag=tag, title=title, formula=formula, value=value,
                               unit=unit, status=status, note=note))
        return value

    def head(self, tag, title):
        self.steps.append(dict(tag=tag, title=title, formula="", value=None, unit="",
                               status="", note="", header=True))

    def text(self, tag, note):
        self.steps.append(dict(tag=tag, title="", formula="", value=None, unit="",
                               status="", note=note, plain=True))

    def for_tags(self, *tags):
        return [s for s in self.steps if s["tag"] in tags]


def fmt(v, d=4):
    """Short number formatting used everywhere in the UI."""
    if v is None:
        return "-"
    if isinstance(v, str):
        return v
    if isinstance(v, bool):
        return "yes" if v else "no"
    try:
        v = float(v)
    except (TypeError, ValueError):
        return str(v)
    a = abs(v)
    if a == 0:
        return "0"
    if a >= 1e5:
        return f"{v:,.0f}".replace(",", " ")
    if a >= 100:
        return f"{v:.1f}"
    if a >= 1:
        return f"{v:.{d}f}".rstrip("0").rstrip(".")
    return f"{v:.{d}g}"
