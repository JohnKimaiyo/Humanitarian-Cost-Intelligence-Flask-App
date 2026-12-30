import json
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest, RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

RATIOS = {
    "Cost per beneficiary": ("Actual_Expenditure_USD", "Actual_Participants", 1),
    "Cost per outcome": ("Actual_Expenditure_USD", "Successful_Outcomes", 1),
    "Budget utilization": ("Actual_Expenditure_USD", "Approved_Budget_USD", 100),
    "Outcome rate": ("Successful_Outcomes", "Actual_Participants", 100),
}


def columns(df):
    nums = [c for c in df.select_dtypes("number")
            if c != "Year" and not c.lower().endswith("id")]
    cats = [c for c in df.columns
            if c == "Year" or (c not in df.select_dtypes("number")
                               and 1 < df[c].nunique() <= 100)]
    return nums, cats


def options(df):
    nums, cats = columns(df)
    ratios = [k for k, (a, b, _) in RATIOS.items() if a in nums and b in nums]
    values = {c: sorted(map(str, df[c].dropna().unique())) for c in cats}
    if "Year" in values:
        values["Year"] = [v.removesuffix(".0") for v in values["Year"]]
    return {"numeric": nums, "categorical": cats, "ratios": ratios, "values": values}


def reply(title, text, table, kind=None, labels=None, data=None, series=None):
    out = {"title": title, "text": text, "chart": None,
           "table": json.loads(table.head(50).round(3).to_json(orient="split", index=False))}
    if kind:
        points = data if kind == "scatter" else json.loads(pd.Series(data).to_json(orient="values"))
        datasets = series or [{"label": title, "data": points}]
        out["chart"] = {"type": kind, "data": {"labels": labels, "datasets": datasets}}
    return out


def apply_filters(df, filters):
    for col, value in (filters or {}).items():
        if col in df and value:
            if pd.api.types.is_numeric_dtype(df[col]):
                df = df[df[col] == float(value)]
            else:
                df = df[df[col].astype(str) == str(value)]
    if df.empty:
        raise ValueError("No rows match those filters.")
    return df


def aggregate(df, group, target, agg):
    if target in RATIOS:
        a, b, m = RATIOS[target]
        g = df.dropna(subset=[a, b]).groupby(group)[[a, b]].sum()
        return (g[a] / g[b].replace(0, np.nan) * m).rename(target)
    if agg == "count" or not target:
        return df.groupby(group).size().rename("Rows")
    return df.groupby(group)[target].agg(agg).rename(target)


def features(df, exclude):
    nums, cats = columns(df)
    use_n = [c for c in nums + (["Year"] if "Year" in df else []) if c != exclude]
    use_c = [c for c in cats if c not in (exclude, "Year")]
    x = pd.get_dummies(df[use_n + use_c], columns=use_c, dtype=float)
    if x.shape[1] == 0:
        raise ValueError("Not enough columns for machine learning.")
    filled = SimpleImputer(strategy="median", keep_empty_features=True).fit_transform(x)
    return pd.DataFrame(filled, columns=x.columns, index=df.index)


def predict(df, target):
    df = df.dropna(subset=[target])
    if len(df) < 20:
        raise ValueError("Prediction needs at least 20 rows.")
    x, y = features(df, target), df[target]
    regression = target in columns(df)[0]
    model = (RandomForestRegressor if regression else RandomForestClassifier)(
        n_estimators=200, random_state=42)
    xa, xb, ya, yb = train_test_split(x, y, test_size=0.25, random_state=42)
    score = model.fit(xa, ya).score(xb, yb)
    top = pd.Series(model.feature_importances_, index=x.columns).nlargest(10)
    metric = "R²" if regression else "accuracy"
    text = (f"Random forest, tested on {len(yb)} unseen rows: {metric} = {score:.2f}. "
            "Importance shows association, not cause. Check for columns that are "
            "derived from the target, which inflate the score.")
    return reply(f"What predicts {target}", text,
                 top.rename("Importance").rename_axis("Feature").reset_index(),
                 "bar", list(top.index), top.values)


def run(df, spec):
    task, target = spec.get("task", "summary"), spec.get("target") or None
    agg = spec.get("agg") if spec.get("agg") in ("sum", "mean", "count") else "sum"
    df = apply_filters(df, spec.get("filters"))
    nums, cats = columns(df)
    all_cats = options(df)["categorical"]
    group = spec.get("group") or (all_cats[0] if all_cats else None)
    if target not in nums + cats + list(RATIOS):
        target = None
    if task != "predict" and target in cats:
        target = None
    number = target if target in nums else (nums[0] if nums else None)
    if task != "summary" and task != "group" and not number:
        raise ValueError("This analysis needs a numeric column.")

    if task == "summary":
        table = df[nums].describe().T.rename_axis("Column").reset_index() if nums else df.describe().T.reset_index()
        return reply("Summary", f"{len(df)} rows, {len(df.columns)} columns.", table)
    if task in ("group", "trend"):
        key = "Year" if task == "trend" else group
        if key not in df:
            raise ValueError("No column to group by (trends need a Year column).")
        s = aggregate(df, key, target, agg)
        if task == "group":
            s = s.sort_values(ascending=False).head(25)
        labels = [str(v).removesuffix(".0") for v in s.index]
        label = s.name if target in RATIOS or s.name == "Rows" else f"{agg} of {s.name}"
        return reply(f"{label} by {key}", f"Based on {len(df)} rows.", s.reset_index(),
                     "line" if task == "trend" else "bar", labels, s.values)
    if task == "correlation":
        corr = df[nums].corr()
        s = corr[number].drop(number).dropna().sort_values()
        return reply(f"Correlation with {number}", "Ranges from -1 to 1.",
                     corr.rename_axis("Column").reset_index(), "bar", list(s.index), s.values)
    if task == "distribution":
        count, edges = np.histogram(df[number].dropna(), bins=12)
        labels = [f"{a:,.0f} to {b:,.0f}" for a, b in zip(edges, edges[1:])]
        return reply(f"Distribution of {number}", "Rows in each range.",
                     pd.DataFrame({"Range": labels, "Rows": count}), "bar", labels, count)
    if task == "predict":
        return predict(df, target or number)
    if task == "forecast":
        if "Year" not in df:
            raise ValueError("Forecasting needs a Year column.")
        s = aggregate(df.dropna(subset=["Year"]), "Year", target or number, agg)
        s = s.dropna()
        if len(s) < 3:
            raise ValueError("Forecasting needs at least 3 years of data.")
        years = s.index.astype(int)
        future = np.arange(years.max() + 1, years.max() + 4)
        fit = np.polyval(np.polyfit(years, s.values, 1), future)
        labels = [str(y) for y in [*years, *future]]
        series = [{"label": "Actual", "data": [*map(float, s.values), None, None, None]},
                  {"label": "Forecast", "borderDash": [6, 4],
                   "data": [None] * len(s) + [float(v) for v in fit]}]
        return reply(f"Forecast of {s.name}", "Straight-line trend, a rough guide only.",
                     pd.DataFrame({"Year": future, "Forecast": fit}), "line", labels, [], series)
    if len(df) < 10:
        raise ValueError("This analysis needs at least 10 rows.")
    x = StandardScaler().fit_transform(features(df, None))
    xname = number
    yname = next((c for c in nums if c != xname), xname)
    if task == "cluster":
        flag = KMeans(n_clusters=3, n_init=10, random_state=42).fit_predict(x)
        names, title = ["Cluster 1", "Cluster 2", "Cluster 3"], "Clusters"
    else:
        flag = (IsolationForest(random_state=42, contamination=0.05).fit_predict(x) == -1).astype(int)
        names, title = ["Typical", "Unusual"], "Anomalies"
    series = [{"label": n, "data": [{"x": float(a), "y": float(b)} for a, b in
               df.loc[flag == i, [xname, yname]].dropna().values]} for i, n in enumerate(names)]
    if task == "cluster":
        table = df.assign(Cluster=flag + 1).groupby("Cluster")[nums].mean().reset_index()
        text = "Three groups of similar rows. The table shows their averages."
    else:
        table, text = df[flag == 1], f"{flag.sum()} rows flagged for review (about 5%)."
    return reply(title, f"{text} Chart: {xname} (across) and {yname} (up).",
                 table, "scatter", None, [], series)