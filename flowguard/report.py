"""Write reports/quality.md. Every number comes from the run result."""
from pathlib import Path


def write_report(r, path):
    n = r["rows_in"]
    lines = [
        "# FlowGuard quality report", "",
        f"- Rows in: {n:,}",
        f"- Rows quarantined (distinct): {r['quarantined_rows']:,} ({r['quarantined_rows'] / n:.2%})",
        f"- Rows in fact_trips: {r['fact_rows']:,}", "",
        "## Rows breaking each rule", "",
        "A row can break more than one rule, so these can sum to more than the distinct total.", "",
        "| Rule | Rows breaking it | Missing | Out of range |", "|---|---:|---:|---:|",
    ]
    lines += [f"| {k} | {v['total']:,} | {v['missing']:,} | {v['out_of_range']:,} |" for k, v in r["per_rule"].items()]
    lines += ["", "## Mart row counts", "", "| Mart | Rows |", "|---|---:|"]
    lines += [f"| {k} | {v:,} |" for k, v in r["marts"].items()]
    a = r["anomalies"]
    lines += ["", f"## Top 10 fare-per-mile anomalies (of {len(a):,} flagged zone-hours)", "",
              "| Zone | Hour | Trips | Fare/mile | Zone median | Robust z |", "|---|---|---:|---:|---:|---:|"]
    for _, x in a.head(10).iterrows():
        lines.append(f"| {x.zone} | {x.pickup_hour:%Y-%m-%d %H:00} | {x.trips} | "
                     f"{x.fare_per_mile:.2f} | {x.zone_median:.2f} | {x.robust_z:.1f} |")
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines) + "\n")
