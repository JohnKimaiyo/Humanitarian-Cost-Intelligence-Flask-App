"""Lenient cleaning: fix what we can, warn about the rest, reject only empty files."""
import re
import pandas as pd

ALIASES = {
    "Programme_ID": ["programmeid", "programid", "projectid"],
    "Country": ["country"],
    "Donor": ["donor", "funder"],
    "Year": ["year", "fiscalyear", "fy"],
    "Intervention": ["intervention", "sector"],
    "Approved_Budget_USD": ["approvedbudgetusd", "approvedbudget", "budget", "budgetusd"],
    "Actual_Expenditure_USD": ["actualexpenditureusd", "actualexpenditure", "expenditure", "spend"],
    "Actual_Participants": ["actualparticipants", "participants", "beneficiaries"],
    "Successful_Outcomes": ["successfuloutcomes", "outcomes"],
}
BLANKS = ["", "-", "na", "n/a", "nan", "none", "null", "#n/a"]


def read_file(path):
    if path.lower().endswith((".xlsx", ".xls")):
        return pd.read_excel(path)
    try:
        return pd.read_csv(path, sep=None, engine="python", encoding="utf-8-sig")
    except UnicodeDecodeError:
        return pd.read_csv(path, sep=None, engine="python", encoding="latin-1")


def clean(df):
    notes = []
    df = df.dropna(how="all").dropna(axis=1, how="all").copy()
    if df.empty:
        raise ValueError("The file has no data.")

    lookup = {a: name for name, al in ALIASES.items() for a in al}
    names = []
    for col in df.columns:
        key = re.sub(r"[^a-z0-9]", "", str(col).lower())
        name = lookup.get(key) or re.sub(r"\W+", "_", str(col).strip()).strip("_") or "Column"
        base, i = name, 2
        while name in names:
            name, i = f"{base}_{i}", i + 1
        names.append(name)
    df.columns = names

    for col in df.columns:
        if pd.api.types.is_numeric_dtype(df[col]) or pd.api.types.is_datetime64_any_dtype(df[col]):
            continue
        text = df[col].astype("string").str.strip()
        text = text.mask(text.str.lower().isin(BLANKS))
        number = pd.to_numeric(
            text.str.replace(r"(?i)usd|kes|[$,%\s]", "", regex=True), errors="coerce")
        filled = text.notna().sum()
        if filled and number.notna().sum() / filled >= 0.7:
            bad = int(filled - number.notna().sum())
            if bad:
                notes.append(f"{col}: {bad} unreadable values left blank.")
            df[col] = number.astype(float)
        else:
            df[col] = text.fillna("Unknown").astype(object)

    dupes = int(df.duplicated().sum())
    if dupes:
        df = df.drop_duplicates()
        notes.append(f"Removed {dupes} duplicate rows.")

    for col in df.select_dtypes("number"):
        missing, negative = int(df[col].isna().sum()), int((df[col] < 0).sum())
        if missing:
            notes.append(f"{col}: {missing} blank values (kept).")
        if negative:
            notes.append(f"{col}: {negative} negative values (kept, please check).")
    return df.reset_index(drop=True), notes