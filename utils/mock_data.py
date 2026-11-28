"""Deterministic mock electronics repair dataset generator for Demo Mode."""

from __future__ import annotations

from datetime import date, timedelta
import random
import pandas as pd


_CATEGORY_PROFILES: dict[str, dict[str, object]] = {
    "Smartphone": {
        "weight": 26,
        "brands": ["Apple", "Samsung", "Google", "Xiaomi", "OnePlus"],
        "problems": [
            ("Battery Degradation", 30),
            ("Broken / Cracked Screen", 28),
            ("Charging Port Failure", 18),
            ("Water / Liquid Damage", 10),
            ("Audio / Speaker Distortion", 8),
            ("Software / Firmware Lock", 6),
        ],
        "success_prob": 0.56,
        "partial_prob": 0.16,
    },
    "Laptop": {
        "weight": 24,
        "brands": ["Dell", "Lenovo", "HP", "Apple", "Asus"],
        "problems": [
            ("Battery Degradation", 24),
            ("Overheating / Thermal Throttling", 20),
            ("Keyboard / Trackpad Fault", 18),
            ("Charging Port Failure", 14),
            ("Broken / Cracked Screen", 12),
            ("Storage / SSD Failure", 12),
        ],
        "success_prob": 0.64,
        "partial_prob": 0.15,
    },
    "Audio / Headphones": {
        "weight": 13,
        "brands": ["Sony", "Bose", "Apple", "Sennheiser", "JBL"],
        "problems": [
            ("Battery Degradation", 28),
            ("Solder Joint / Loose Connector", 26),
            ("Audio / Speaker Distortion", 22),
            ("Charging Port Failure", 14),
            ("Water / Liquid Damage", 10),
        ],
        "success_prob": 0.44,
        "partial_prob": 0.14,
    },
    "Small Kitchen Appliance": {
        "weight": 12,
        "brands": ["Philips", "Breville", "Bosch", "KitchenAid", "Cuisinart"],
        "problems": [
            ("Power Supply / No Power", 30),
            ("Motor / Mechanical Jam", 28),
            ("Solder Joint / Loose Connector", 18),
            ("Overheating / Thermal Throttling", 14),
            ("Water / Liquid Damage", 10),
        ],
        "success_prob": 0.67,
        "partial_prob": 0.13,
    },
    "Tablet": {
        "weight": 9,
        "brands": ["Apple", "Samsung", "Lenovo", "Microsoft"],
        "problems": [
            ("Broken / Cracked Screen", 34),
            ("Battery Degradation", 28),
            ("Charging Port Failure", 20),
            ("Software / Firmware Lock", 10),
            ("Audio / Speaker Distortion", 8),
        ],
        "success_prob": 0.48,
        "partial_prob": 0.16,
    },
    "Gaming Console": {
        "weight": 7,
        "brands": ["Sony", "Microsoft", "Nintendo"],
        "problems": [
            ("Overheating / Thermal Throttling", 28),
            ("Charging Port Failure", 24),
            ("Storage / SSD Failure", 18),
            ("Power Supply / No Power", 16),
            ("Motor / Mechanical Jam", 14),
        ],
        "success_prob": 0.59,
        "partial_prob": 0.17,
    },
    "Desktop PC": {
        "weight": 5,
        "brands": ["Custom Build", "Dell", "HP", "Lenovo"],
        "problems": [
            ("Power Supply / No Power", 28),
            ("Storage / SSD Failure", 24),
            ("Overheating / Thermal Throttling", 24),
            ("Software / Firmware Lock", 14),
            ("Solder Joint / Loose Connector", 10),
        ],
        "success_prob": 0.82,
        "partial_prob": 0.10,
    },
    "Monitor / TV": {
        "weight": 4,
        "brands": ["LG", "Samsung", "Dell", "Sony"],
        "problems": [
            ("Power Supply / No Power", 38),
            ("Broken / Cracked Screen", 28),
            ("Solder Joint / Loose Connector", 20),
            ("Overheating / Thermal Throttling", 14),
        ],
        "success_prob": 0.45,
        "partial_prob": 0.12,
    },
}

_BARRIERS_BY_STATUS: dict[str, list[tuple[str, int]]] = {
    "Failed": [
        ("Spare Parts Unavailable", 28),
        ("Cost Exceeds Replacement", 24),
        ("Proprietary Screws / Glue", 18),
        ("Software / DRM Pairing Lock", 13),
        ("Discontinued Component", 10),
        ("Missing Repair Manual / Schematics", 7),
    ],
    "Partial": [
        ("Spare Parts Unavailable", 29),
        ("Missing Repair Manual / Schematics", 24),
        ("Specialized Tools Required", 20),
        ("Cost Exceeds Replacement", 15),
        ("Proprietary Screws / Glue", 12),
    ],
    "Succeeded": [
        ("No Barrier / Smooth Repair", 68),
        ("Proprietary Screws / Glue", 12),
        ("Missing Repair Manual / Schematics", 10),
        ("Specialized Tools Required", 6),
        ("Spare Parts Unavailable", 4),
    ],
}


def _weighted_choice(rng: random.Random, weighted_items: list[tuple[str, int]]) -> str:
    labels = [item[0] for item in weighted_items]
    weights = [item[1] for item in weighted_items]
    return rng.choices(labels, weights=weights, k=1)[0]


def get_mock_data(num_records: int = 360, seed: int = 42) -> pd.DataFrame:
    """Generate a deterministic, realistic electronics repair DataFrame."""
    rng = random.Random(seed)
    categories = list(_CATEGORY_PROFILES.keys())
    category_weights = [int(_CATEGORY_PROFILES[c]["weight"]) for c in categories]

    start_date = date(2021, 1, 10)
    total_days = (date(2025, 11, 15) - start_date).days

    records: list[dict[str, object]] = []
    for idx in range(1, num_records + 1):
        category = rng.choices(categories, weights=category_weights, k=1)[0]
        profile = _CATEGORY_PROFILES[category]

        brand = rng.choice(profile["brands"])  # type: ignore[arg-type]
        problem = _weighted_choice(rng, profile["problems"])  # type: ignore[arg-type]

        # Slightly upward trend in repairability over recent years
        repair_dt = start_date + timedelta(days=rng.randint(0, total_days))
        year_bonus = max(0, repair_dt.year - 2021) * 0.015

        roll = rng.random()
        success_cutoff = min(0.92, float(profile["success_prob"]) + year_bonus)
        partial_cutoff = min(0.98, success_cutoff + float(profile["partial_prob"]))

        if roll < success_cutoff:
            status = "Succeeded"
        elif roll < partial_cutoff:
            status = "Partial"
        else:
            status = "Failed"

        # Smartphones & Tablets face higher adhesive / DRM pairing friction
        barrier = _weighted_choice(rng, _BARRIERS_BY_STATUS[status])
        if category in {"Smartphone", "Tablet"} and status != "Succeeded" and rng.random() < 0.25:
            barrier = rng.choice(["Proprietary Screws / Glue", "Software / DRM Pairing Lock"])

        est_cost = round(rng.uniform(12.0, 145.0), 2) if status != "Failed" else round(rng.uniform(45.0, 260.0), 2)

        records.append(
            {
                "repair_id": f"REP-{idx:04d}",
                "repair_date": repair_dt.isoformat(),
                "year": repair_dt.year,
                "device_category": category,
                "brand": brand,
                "problem": problem,
                "repair_status": status,
                "repair_barrier": barrier,
                "estimated_cost_usd": est_cost,
            }
        )

    df = pd.DataFrame(records)
    df = df.sort_values("repair_date").reset_index(drop=True)
    return df
