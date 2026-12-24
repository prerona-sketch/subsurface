import pandas as pd

def load_utilities(path):
    df = pd.read_csv(path)
    nums = ["x1", "y1", "z1", "x2", "y2", "z2", "diameter"]
    raw = df[nums].copy()
    df[nums] = df[nums].apply(pd.to_numeric, errors="coerce")

    required = ["x1", "y1", "x2", "y2", "diameter"]
    text_in_number = (df[nums].isna() & raw.notna()).any(axis=1)
    bad = (df[required].isna().any(axis=1) | text_in_number
           | (df["diameter"] <= 0) | (df["z1"] < 0) | (df["z2"] < 0)
           | ~df["confidence"].isin(["high", "medium", "low"])
           | df["id"].duplicated())

    good = df[~bad].copy()
    good["depth_unknown"] = good["z1"].isna() | good["z2"].isna()
    good.attrs["problems"] = [f"Rejected row: {i}" for i in df[bad]["id"]]
    return good

def find_conflicts(df, path, tolerance=0.2):
    other = pd.read_csv(path)
    both = df.merge(other, on="id", suffixes=("", "_new"))
    warnings = []
    for _, row in both.iterrows():
        for col in ["x1", "y1", "z1", "x2", "y2", "z2"]:
            diff = abs(row[col] - row[col + "_new"])
            if diff > tolerance:
                warnings.append(f"{row['id']}: {col} differs by {diff:.1f} m")
    return warnings

if __name__ == "__main__":
    print(load_utilities("data/utilities.csv"))