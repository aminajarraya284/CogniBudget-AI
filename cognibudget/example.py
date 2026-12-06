"""Hand-authored teaching fixture. No real model, measurement or dataset row."""
import pandas as pd
from cognibudget.audit import BENCHMARKS, KEY

def example_catalog():
    rows = []
    for model, energy, carbon, water, terminal in [
        ("Atelier A", 8, 3, 9, 55), ("Atelier B", 4, 2, 10, 59),
        ("Atelier C", 2, 1, 5, 42), ("Atelier D", 3, 2, 6, None),
    ]:
        row = dict.fromkeys(BENCHMARKS, 55.)
        row.update(Model=model, Host="Atelier fictif", Hardware="Simulé",
                   energy=energy, carbon=carbon, water=water, terminal=terminal,
                   date=pd.Timestamp("2000-01-01"), latency=1., ContextWindow="16k")
        row.update({"Query Length": 1500, "MedianTokens/s": 40, "API ID": model[-1]})
        row["key"] = " | ".join(row[col] for col in KEY)
        rows.append(row)
    return pd.DataFrame(rows)
