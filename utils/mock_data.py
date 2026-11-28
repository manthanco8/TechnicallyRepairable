"""Synthetic dashboard demo data; never presented as real ORA statistics."""
from __future__ import annotations
import numpy as np
import pandas as pd

FAULTS = {
    "Laptops": ["Battery failure", "Screen damage", "Keyboard fault", "Overheating", "Won't power on"],
    "Smartphones": ["Cracked screen", "Battery degradation", "Charging port", "Water damage", "Software crash"],
    "Tablets": ["Cracked screen", "Battery degradation", "Charging port", "Won't power on"],
    "Washing machines": ["Drum bearing noise", "Pump blockage", "Door seal leak", "Control board fault"],
    "Televisions": ["Backlight failure", "Power supply fault", "No picture", "HDMI port fault"],
    "Headphones": ["Cable fault", "Battery degradation", "Driver failure", "Headband break"],
    "Vacuum cleaners": ["Motor failure", "Blocked filter", "Battery degradation", "Brush roll jam"],
    "Game consoles": ["Disc drive fault", "Overheating", "HDMI port fault", "Controller drift"],
}
CATEGORY_WEIGHTS = [0.20, 0.24, 0.10, 0.12, 0.09, 0.09, 0.08, 0.08]
BARRIERS = ["Spare parts unavailable", "Glued or sealed casing", "No repair manual",
            "Cost exceeds value", "Proprietary screws or tools", "Software lock or pairing"]
BARRIER_WEIGHTS = [0.26, 0.22, 0.12, 0.20, 0.10, 0.10]


def generate_mock_data(n: int = 1200, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    categories = list(FAULTS)
    start, end = pd.Timestamp("2019-01-01"), pd.Timestamp("2025-12-31")
    span = (end - start).days
    rows = []
    for index in range(n):
        category = categories[rng.choice(len(categories), p=CATEGORY_WEIGHTS)]
        faults = FAULTS[category]
        weights = np.array([0.5 ** k for k in range(len(faults))])
        problem = faults[rng.choice(len(faults), p=weights / weights.sum())]
        date = start + pd.Timedelta(days=int(span * rng.beta(1.6, 1.0)))
        fix_probability = 0.50 + 0.04 * (date.year - 2019)
        if rng.random() < fix_probability:
            status = "Repaired"
            barrier = rng.choice(BARRIERS, p=BARRIER_WEIGHTS) if rng.random() < 0.10 else None
        else:
            status = "Partial" if rng.random() < 0.25 else "Failed"
            barrier = rng.choice(BARRIERS, p=BARRIER_WEIGHTS) if rng.random() < 0.85 else None
        rows.append((f"R{index + 1:05d}", date.date().isoformat(), date.year,
                     category, problem, status, barrier))
    return pd.DataFrame(rows, columns=[
        "record_id", "date", "year", "category", "problem", "status", "barrier"
    ])
