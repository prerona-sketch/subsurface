# Subsurface: underground utility mapping and dig risk check

INVENTRA 2026, PS-03. A prototype that shows underground utilities in 3D, lets you place a planned excavation and reports what it might hit.

**It is not a substitute for field verification or an excavation permit. All data is fictional.**

## Features
- 3D view built from CSV records, with layer toggles
- Editable excavation box
- High / Medium / Low risk, with extra margin for less reliable records
- Unknown depth shown as a 0.5–3 m band
- Conflict warnings between two surveys
- Rejection of invalid rows
- Connections between same-type segments
- Cross-section view and downloadable risk report

## Setup
```
pip install -r requirements.txt
streamlit run app.py
```

## Demo path
1. Note the rejected row X1.
2. Rotate the 3D view and toggle layers.
3. Move the dig sliders and watch the risk report.
4. Set X 5–15, Y 6.0–7.3, depth 2: P1 shows Medium.
5. Check the record conflicts, connections and cross-section.

## Tests and evaluation
```
python test_geometry.py
python evaluate.py
```

Results on 300 random dig boxes (seed 42), synthetic data. A true conflict is a gap of 0.5 m or less to the simulated true pipe.

| Method | Precision | Recall | Missed | False alarms |
|---|---|---|---|---|
| Direct hit only | 1.000 | 0.547 | 191 | 0 |
| Clearance only | 0.971 | 0.791 | 88 | 10 |
| Ours | 0.810 | 0.991 | 4 | 98 |

## Data
- `data/utilities.csv`: metres, z is depth below ground
- `data/survey2.csv`: second survey used for conflict warnings

## Limitations
- Record errors used in the evaluation are assumed, not measured, and the safety margins were chosen with the same confidence levels in mind.
- Pipes are straight segments; distance is sampled at 2001 points per segment.
- Higher recall comes with more false alarms.
- Cross-sections are along X only.

## Disclosures
- AI assistance: Claude (Anthropic) helped choose the approach, wrote most of the code and drafted this README.
- Libraries: Streamlit, Plotly, NumPy, pandas.
