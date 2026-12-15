"""Plot Figure S1 from the saved future-path simulation summaries. Run from the repository root."""
import csv
from pathlib import Path

import reportlab
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas


def render():
    # Use the same columns and range as simulate_future_path_motivation.outputs.
    source = Path("results/simulations/future_path/tables/sim_time_series_summary.csv")
    with source.open(newline="") as stream:
        rows = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(stream)]
    series = ("common", "personalized")
    low = min(r[f"{key}_lo"] for r in rows for key in series)
    high = max(r[f"{key}_hi"] for r in rows for key in series)
    pad = 0.08 * (high - low)
    low, high = low - pad, high + pad
    left, right, bottom, top = 52, 438, 36, 219

    def x(t):
        return left + (right - left) * (t - 1) / (len(rows) - 1)

    def y(v):
        return bottom + (top - bottom) * (v - low) / (high - low)

    pdfmetrics.registerFont(TTFont("Vera", str(Path(reportlab.__file__).parent / "fonts/Vera.ttf")))
    out = Path(__file__).with_name("figure-s1.pdf")
    cv = Canvas(str(out), pagesize=(450, 246), invariant=1)
    cv.setTitle("Figure S1. Future-path derivatives by starting decision time")
    cv.setFillColor(HexColor("#202020"))
    cv.setFont("Vera", 10)
    cv.drawCentredString((left + right) / 2, 5, "Starting decision time t")
    cv.saveState()
    cv.translate(11, (top + bottom) / 2)
    cv.rotate(90)
    cv.drawCentredString(0, 0, "Derivative of future average utility")
    cv.restoreState()
    cv.setStrokeColor(HexColor("#777777"))
    cv.setLineWidth(0.55)
    cv.rect(left, bottom, right - left, top - bottom)
    cv.setFont("Vera", 9.5)
    for t in (1, 25, 50, 75, 100):
        cv.line(x(t), bottom, x(t), bottom - 3)
        cv.drawCentredString(x(t), bottom - 14, str(t))
    for v in (0.005, 0.010, 0.015, 0.020, 0.025):
        cv.line(left - 3, y(v), left, y(v))
        cv.drawRightString(left - 6, y(v) - 3.25, f"{v:.3f}")

    for name, colour, band, label, pos in (
        ("common", "#4d4d4d", "#e8e8e8", "Common g = 1", 15),
        ("personalized", "#0072b2", "#deedf5", "Personalized g = X", 113),
    ):
        def curve(stat):
            return [(x(r["time"]), y(r[f"{name}_{stat}"])) for r in rows]

        def path(points):
            p = cv.beginPath()
            p.moveTo(*points[0])
            for pt in points[1:]:
                p.lineTo(*pt)
            return p

        region = path(curve("lo") + curve("hi")[::-1])
        region.close()
        cv.setFillColor(HexColor(band))
        cv.drawPath(region, stroke=0, fill=1)
        cv.setStrokeColor(HexColor(colour))
        cv.setFillColor(HexColor(colour))
        cv.setLineWidth(1.8)
        cv.line(pos, 233, pos + 14, 233)
        cv.drawString(pos + 19, 230, label)
        cv.drawPath(path(curve("mean")))
        cv.setStrokeColor(HexColor("#101820"))
        cv.setDash(3, 2)
        cv.setLineWidth(0.7)
        cv.drawPath(path(curve("truth")))
        cv.setDash()
    cv.setFillColor(HexColor("#202020"))
    cv.drawRightString(right, 230, "Solid = Monte Carlo mean, dashed = exact")
    cv.save()


if __name__ == "__main__":
    render()
