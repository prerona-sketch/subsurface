from collections import namedtuple
from geometry import gap_to_box, risk_level
from loader import load_utilities

Pipe = namedtuple("Pipe", "x1 y1 z1 x2 y2 z2 diameter")
pipe = Pipe(0, 2, 1.2, 30, 2, 1.2, 0.3)

def check(y_min, y_max, expected):
    box = (5, 15, y_min, y_max, 0, 2)
    got = risk_level(gap_to_box(pipe, box))
    assert got == expected, f"expected {expected}, got {got}"

check(1, 3, "High")        # box contains the pipe
check(2.45, 4, "Medium")   # 0.3 m gap
check(4, 5, "Low")         # 1.85 m gap
print("Hit, near miss, safe: PASS")

df = load_utilities("data/utilities.csv")
assert df[df["depth_unknown"]]["id"].tolist() == ["T1"]
print("Unknown depth flagged: PASS")

assert "X1" not in df["id"].tolist()
assert "Rejected row: X1" in df.attrs["problems"]
print("Bad row rejected: PASS")