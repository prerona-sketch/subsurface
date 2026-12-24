import numpy as np
from loader import load_utilities

def gap_to_box(row, box):
    # points along the pipe centreline
    t = np.linspace(0, 1, 2001)[:, None]
    start = np.array([row.x1, row.y1, row.z1], dtype=float)
    end = np.array([row.x2, row.y2, row.z2], dtype=float)
    points = start + t * (end - start)

    low = np.array(box[0::2])    # xmin, ymin, zmin
    high = np.array(box[1::2])   # xmax, ymax, zmax
    outside = np.maximum(np.maximum(low - points, points - high), 0)
    return np.linalg.norm(outside, axis=1).min() - row.diameter / 2

def risk_level(gap, clearance=0.5):
    if gap <= 0:
        return "High"
    if gap > 0 and gap < clearance:
        return "Medium"
    else:
        return "Low"
if __name__ == "__main__":
    box = (5, 15, 1, 3, 0, 2)  # xmin, xmax, ymin, ymax, zmin, zmax
    for row in load_utilities("data/utilities.csv").itertuples():
        if row.depth_unknown:
            print(row.id, "VERIFY ON SITE")
        else:
            gap = gap_to_box(row, box)
            print(row.id, round(gap, 2), risk_level(gap))