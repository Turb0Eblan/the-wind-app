"""Writing a calculation to a folder: tables (CSV), charts (PNG), log (text) and inputs (JSON)."""
import os

from ..core.calc import fmt
from .widgets import write_csv


def _safe(name):
    return "".join(ch if ch.isalnum() or ch in "-." else "_" for ch in name).strip("_")


def export_everything(r, charts, d):
    from matplotlib.figure import Figure
    for name, (cols, rows) in r["tables"].items():
        write_csv(os.path.join(d, _safe(name) + ".csv"), cols, rows)
    for k, (name, fn) in enumerate(charts):
        fig = Figure(figsize=(11, 6))
        fn(fig, r)
        try:
            fig.tight_layout()
        except Exception:
            pass
        fig.savefig(os.path.join(d, f"chart_{k + 1:02d}_{_safe(name)}.png"), dpi=150)
    with open(os.path.join(d, "calculation_log.txt"), "w", encoding="utf-8") as f:
        f.write(log_text(r))
    r["params"].save(os.path.join(d, "inputs.json"))


def log_text(r):
    out = []
    for s in r["log"].steps:
        if s.get("header"):
            out.append(f"\n== {s['title']}")
        elif s.get("plain"):
            out.append("  " + s["note"])
        else:
            line = f"  {s['title']}"
            if s["formula"] or s["value"] is not None:
                line += f": {s['formula']}"
                if s["value"] is not None:
                    line += f" = {fmt(s['value'])} {s['unit']}"
            if s["status"]:
                line += f" [{s['status']}]"
            out.append(line)
            if s["note"]:
                out.append("      " + s["note"])
    return "\n".join(out) + "\n"
