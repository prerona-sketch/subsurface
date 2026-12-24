import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from geometry import gap_to_box, risk_level
from loader import find_conflicts, load_utilities

COLORS = {"water": "blue", "sewer": "brown", "gas": "orange",
          "power": "red", "telecom": "green"}
MARGIN = {"high": 0.0, "medium": 0.2, "low": 0.5}

df = load_utilities("data/utilities.csv")
st.title("Underground Utility Map")
for problem in df.attrs["problems"]:
    st.error(problem)
layers = st.multiselect("Layers", list(COLORS), default=list(COLORS))

st.sidebar.header("Planned dig (m)")
x1, x2 = st.sidebar.slider("X range", 0.0, 30.0, (5.0, 15.0))
y1, y2 = st.sidebar.slider("Y range", 0.0, 10.0, (1.0, 3.0))
depth = st.sidebar.slider("Dig depth", 0.1, 4.0, 2.0)
box = (x1, x2, y1, y2, 0, depth)

# 3D view
fig = go.Figure()
for row in df.itertuples():
    if row.type not in layers:
        continue

    x, y = [row.x1, row.x2], [row.y1, row.y2]
    if row.depth_unknown:
        # translucent band for possible depths 0.5 to 3 m
        fig.add_trace(go.Mesh3d(
            x=x + x[::-1], y=y + y[::-1], z=[0.5, 0.5, 3, 3],
            i=[0, 0], j=[1, 2], k=[2, 3], opacity=0.3,
            color=COLORS[row.type], name=f"{row.id} (depth unknown)",
            showlegend=True))
    else:
        fig.add_trace(go.Scatter3d(
            x=x, y=y, z=[row.z1, row.z2], mode="lines",
            line=dict(color=COLORS[row.type], width=row.diameter * 30),
            name=row.id))

fig.add_trace(go.Mesh3d(
    x=[x1, x2] * 4, y=[y1, y1, y2, y2] * 2, z=[0] * 4 + [depth] * 4,
    alphahull=0, opacity=0.25, color="black", name="Dig area",
    showlegend=True))
fig.update_scenes(zaxis=dict(autorange="reversed", title="Depth (m)"))
fig.update_layout(uirevision="keep")
st.plotly_chart(fig)

# Risk report (covers all utilities, including hidden layers)
report = []
for row in df.itertuples():
    clearance = 0.5 + MARGIN[row.confidence]
    if row.depth_unknown:
        # try every possible depth and keep the closest
        gap = min(gap_to_box(row._replace(z1=d, z2=d), box)
                  for d in [0.5 + 0.1 * n for n in range(26)])
        risk = "VERIFY ON SITE" if gap <= clearance else "Low (depth unknown)"
    else:
        gap = gap_to_box(row, box)
        risk = risk_level(gap, clearance)

    report.append({
        "id": row.id, "type": row.type,
        "from (x, y)": f"({row.x1}, {row.y1})",
        "to (x, y)": f"({row.x2}, {row.y2})",
        "depth (m)": "unknown" if row.depth_unknown else f"{row.z1} to {row.z2}",
        "diameter (m)": row.diameter,
        "gap (m)": round(gap, 2), "risk": risk,
        "confidence": row.confidence, "source": row.source})

st.subheader("Risk report")
st.dataframe(report, hide_index=True)
st.download_button("Download risk report",
                   pd.DataFrame(report).to_csv(index=False),
                   "risk_report.csv", "text/csv")

st.subheader("Record conflicts")
for message in find_conflicts(df, "data/survey2.csv"):
    st.warning(message)

# Cross-section
st.subheader("Cross-section")
cut = st.slider("Slice at X (m)", 0.0, 30.0, 10.0, 0.5)

sec = go.Figure()
for row in df.itertuples():
    r = row.diameter / 2
    if row.type not in layers:
        continue
    if not min(row.x1, row.x2) - r <= cut <= max(row.x1, row.x2) + r:
        continue

    along = row.x1 == row.x2   # pipe lies inside the slice
    t = 0 if along else min(max((cut - row.x1) / (row.x2 - row.x1), 0), 1)
    y = [row.y1, row.y2] if along else [row.y1 + t * (row.y2 - row.y1)]

    if row.depth_unknown:
        sec.add_trace(go.Scatter(
            x=y if along else y * 2, y=[0.5, 3],
            mode="lines", name=f"{row.id} (depth unknown)",
            line=dict(color=COLORS[row.type], dash="dash")))
    else:
        z = [row.z1, row.z2] if along else [row.z1 + t * (row.z2 - row.z1)]
        sec.add_trace(go.Scatter(
            x=y, y=z, name=row.id, mode="lines" if along else "markers",
            marker=dict(color=COLORS[row.type], size=14),
            line=dict(color=COLORS[row.type], width=4)))

if x1 <= cut <= x2:
    sec.add_shape(type="rect", x0=y1, x1=y2, y0=0, y1=depth,
                  fillcolor="black", opacity=0.2)

sec.update_xaxes(title="Y (m)", range=[-1, 11])
sec.update_yaxes(title="Depth (m)", range=[4, 0])
st.plotly_chart(sec)
st.subheader("Connections")
rows = list(df.itertuples())
for i, a in enumerate(rows):
    for b in rows[i + 1:]:
        if a.type != b.type:
            continue
        ends_a = [(a.x1, a.y1, a.z1), (a.x2, a.y2, a.z2)]
        ends_b = [(b.x1, b.y1, b.z1), (b.x2, b.y2, b.z2)]
        for p in ends_a:
            for q in ends_b:
                if all(abs(m - n) <= 0.05 for m, n in zip(p, q)):
                    st.write(f"{a.id} connects to {b.id} at {p}")