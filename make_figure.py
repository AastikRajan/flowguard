"""Figure for the README: rows breaking each contract rule (from reports/quality.md)."""
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from flowguard.contracts import RULES

rows = re.findall(r"^\| (\w+) \| ([\d,]+) \|", open("reports/quality.md", encoding="utf-8").read(), re.M)
rows = [r for r in rows if r[0] in RULES]
names = [r[0] for r in rows]
vals = [int(r[1].replace(",", "")) for r in rows]
fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(names[::-1], vals[::-1], color="tab:blue")
ax.set_xlabel("rows breaking the rule (a row can break several)")
ax.set_title("FlowGuard: contract failures in 600,000 trips")
fig.tight_layout()
fig.savefig("reports/rule_failures.png", dpi=120)
