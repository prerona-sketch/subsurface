import time
import numpy as np
import pandas as pd
from loader import load_utilities
from geometry import gap_to_box

MARGIN = {"high": 0.0, "medium": 0.2, "low": 0.5}
NOISE = {"high": 0.05, "medium": 0.15, "low": 0.3}  # assumed record error (m)

def closest_gap(row, box):
    if not row.depth_unknown:
        return gap_to_box(row, box)
    return min(gap_to_box(row._replace(z1=d, z2=d), box)
               for d in np.linspace(0.5, 3, 26))

rng = np.random.default_rng(42)
rows = list(load_utilities("data/utilities.csv").itertuples())
results = {"baseline": [], "clearance only": [], "ours": []}
seconds = []

for _ in range(300):
    x, y = rng.uniform(0, 25), rng.uniform(0, 8)
    box = (x, x + rng.uniform(2, 10), y, y + rng.uniform(0.5, 3),
           0, rng.uniform(0.5, 3.5))
    for row in rows:
        # simulated "true" pipe: the record plus random error
        dx, dy, dz = rng.normal(0, NOISE[row.confidence], 3)
        z = rng.uniform(0.5, 3) if row.depth_unknown else None
        true = row._replace(
            x1=row.x1 + dx, x2=row.x2 + dx, y1=row.y1 + dy, y2=row.y2 + dy,
            z1=z if z else row.z1 + dz, z2=z if z else row.z2 + dz)
        actual = gap_to_box(true, box) <= 0.5

        start = time.perf_counter()
        ours = closest_gap(row, box) <= 0.5 + MARGIN[row.confidence]
        seconds.append(time.perf_counter() - start)
        base = not row.depth_unknown and gap_to_box(row, box) <= 0

        results["ours"].append((actual, ours))
        results["baseline"].append((actual, base))
        mid = not row.depth_unknown and gap_to_box(row, box) <= 0.5
        results["clearance only"].append((actual, mid))

table = []
for name, pairs in results.items():
    tp = sum(a and p for a, p in pairs)
    fp = sum(p and not a for a, p in pairs)
    fn = sum(a and not p for a, p in pairs)
    table.append({"method": name, "precision": round(tp / (tp + fp), 3),
                  "recall": round(tp / (tp + fn), 3), "missed": fn,
                  "false alarms": fp})

result = pd.DataFrame(table)
print(result.to_string(index=False))
print("Average check time (ms):", round(1000 * np.mean(seconds), 2))
result.to_csv("evaluation_results.csv", index=False)