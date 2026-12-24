import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from geometry import gap_to_box, risk_level
from loader import find_conflicts, load_utilities

COLORS = {"water": "blue", "sewer": "brown", "gas": "orange",
          "power": "red", "telecom": "green"}
MARGIN = {"high": 0.0, "medium": 0.2, "low": 0.5}

st.set_page_config(page_title="Subsurface", layout="wide")
st.markdown("""<style>
.block-container{padding-top:2.5rem}
.hero{background:#22303c;color:#fff;padding:18px 24px;border-bottom:8px solid #f2b705}
.hero h1{color:#fff;padding:0;margin:0}
.hero p{margin:4px 0 0}
[data-testid="stMetric"]{border:1px solid #cfd6dc;border-radius:6px;padding:10px 14px}
</style>
<div class="hero"><h1>Subsurface</h1>
<p>Check what lies under a planned dig. Fictional data; always verify on site.</p></div>""",
            unsafe_allow_html=True)

df = load_utilities("data/utilities.csv")

st.sidebar.header("Planned dig (m)")
x1, x2 = st.sidebar.slider("X range", 0.0, 30.0, (5.0, 15.0))
y1, y2 = st.sidebar.slider("Y range", 0.0, 10.0, (1.0, 3.0))
depth = st.sidebar.slider("Dig depth", 0.1, 4.0, 2.0)
box = (x1, x2, y1, y2, 0, depth)
layers = st.sidebar.multiselect("Layers", list(COLORS), default=list(COLORS))

summary = st.container()
view, risks, section, data = st.tabs(
    ["3D view", "Risk report", "Cross-section", "Data checks"])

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
fig.update_layout(uirevision="keep", height=620,
                  margin=dict(l=0, r=0, t=0, b=0),
                  scene_aspectmode="manual",
                  scene_aspectratio=dict(x=2.2, y=1.2, z=0.7))
view.plotly_chart(fig)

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

def shade(value):
    colors = {"High": "#f8c9c4", "Medium": "#fde7a9",
              "VERIFY ON SITE": "#e3d4f5"}
    return f"background-color: {colors[value]}" if value in colors else ""


found = [r["risk"] for r in report]
for col, (label, key) in zip(summary.columns(3), [
        ("High risk", "High"), ("Medium risk", "Medium"),
        ("Verify on site", "VERIFY ON SITE")]):
    col.metric(label, found.count(key))

table = pd.DataFrame(report)
risks.dataframe(table.style.map(shade, subset=["risk"]).format(
    {"diameter (m)": "{:.2f}", "gap (m)": "{:.2f}"}), hide_index=True)
risks.download_button("Download risk report", table.to_csv(index=False),
                      "risk_report.csv", "text/csv")

data.subheader("Rejected rows")
for problem in df.attrs["problems"]:
    data.error(problem)
data.subheader("Record conflicts")
for message in find_conflicts(df, "data/survey2.csv"):
    data.warning(message)
data.subheader("Connections")
rows = list(df.itertuples())
for i, a in enumerate(rows):
    for b in rows[i + 1:]:
        if a.type != b.type:
            continue
        for p in [(a.x1, a.y1, a.z1), (a.x2, a.y2, a.z2)]:
            for q in [(b.x1, b.y1, b.z1), (b.x2, b.y2, b.z2)]:
                if all(abs(m - n) <= 0.05 for m, n in zip(p, q)):
                    data.write(f"{a.id} connects to {b.id} at {p}")

# Cross-section
cut = section.slider("Slice at X (m)", 0.0, 30.0, 10.0, 0.5)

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
section.plotly_chart(sec)
