# Architecture

```mermaid
flowchart TD
    U[(utilities.csv)] --> L[loader.py<br/>validate rows, flag unknown depth]
    S[(survey2.csv)] --> C[loader.py<br/>find conflicts]
    L --> C
    D[User: dig box sliders] --> R[geometry.py<br/>gap and risk level]
    L --> R
    L --> V[app.py<br/>3D view, cross-section, connections]
    D --> V
    R --> P[Risk report<br/>table and CSV download]
    C --> W[Conflict warnings]
    L --> E[evaluate.py<br/>simulated truth vs baselines]
    R --> E
    P --> H[Human decision:<br/>field verification and excavation permit]
    W --> H
```

**Responsibility boundary:** the tool only advises. People verify on site and decide whether to dig. It uses fictional data and connects to no live systems.
