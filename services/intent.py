"""Keyword-based reading of a chat message. No external AI service needed."""
import re
from services.analysis import RATIOS, options

TASKS = [
    ("forecast", r"forecast|future|next year|project(ion)?\b"),
    ("anomaly", r"anomal|outlier|unusual"),
    ("cluster", r"cluster|segment"),
    ("predict", r"predict|classif|regression|drivers?\b|machine learning|\bml\b"),
    ("correlation", r"correlat|relationship"),
    ("distribution", r"distribution|histogram|spread"),
    ("trend", r"trend|over time|by year"),
    ("summary", r"summar|describe|overview"),
]


def norm(s):
    return " " + re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip() + " "


def parse(message, df):
    msg, opt = norm(message), options(df)
    spec = {"task": next((t for t, p in TASKS if re.search(p, msg)), "group"),
            "agg": "mean" if re.search(r"average|mean", msg) else
                   "count" if re.search(r"count|how many|number of", msg) else "sum",
            "filters": {}}

    def mentioned(cols):
        found = []
        for c in cols:
            words = norm(c).replace(" usd ", " ").split()
            full, last = " " + " ".join(words) + " ", words[-1].rstrip("s") if words else ""
            pos = msg.find(full)
            if pos < 0 and len(last) > 3:
                pos = msg.find(" " + last)
            if pos >= 0:
                found.append((pos, c))
        return [c for _, c in sorted(found)]

    ratio = next((r for r in opt["ratios"] if norm(r) in msg), None)
    nums, cats = mentioned(opt["numeric"]), mentioned(opt["categorical"])
    by = msg.split(" by ", 1)[1] if " by " in msg else ""
    grouped = [c for c in cats if norm(c).strip() in by]
    spec["target"] = ratio or (nums[0] if nums else None)
    spec["group"] = (grouped or cats or [None])[0]

    if spec["task"] == "predict" and not nums and cats:
        spec["target"] = cats[0]

    for col in opt["categorical"]:
        for value in df[col].dropna().unique()[:200]:
            v = norm(value)
            if len(v) > 4 and v in msg:
                spec["filters"][col] = str(value)
    for year in re.findall(r"\b(?:19|20)\d\d\b", msg):
        if "Year" in df:
            spec["filters"]["Year"] = year
    spec["chart"] = next((c for c in ("pie", "doughnut", "line", "bar")
                          if re.search(rf" {c} (chart|graph)", msg)), None)
    return spec