"""Conservative fallback insights used if Member 3's module is unavailable."""
from __future__ import annotations
import pandas as pd


def generate_fallback_insights(df: pd.DataFrame) -> list[str]:
    if df.empty:
        return ["No records match the current filters."]
    tips = []
    if "status" in df:
        conclusive = df[df["status"].isin(["Repaired", "Failed"])]
        if len(conclusive):
            rate = (conclusive["status"] == "Repaired").mean() * 100
            tips.append(
                f"{rate:.0f}% of conclusive repair outcomes were successful "
                f"({len(conclusive):,} Fixed or End of life records)."
            )
        repairable = int((df["status"] == "Repairable").sum())
        if repairable:
            tips.append(f"{repairable:,} records were marked Repairable, separate from success or failure.")
    if "problem" in df:
        values = df["problem"].dropna()
        if len(values):
            counts = values.value_counts()
            tips.append(f"'{counts.index[0]}' is the most frequently recorded problem ({counts.iloc[0]:,} records).")
    if "barrier" in df:
        values = df["barrier"].dropna()
        if len(values):
            counts = values.value_counts()
            tips.append(f"'{counts.index[0]}' is the most frequently recorded barrier ({counts.iloc[0]:,} records).")
            tips.append("These counts describe recorded barriers; they do not prove that removing one would result in a repair.")
    if "year" in df and "status" in df:
        dated = df.dropna(subset=["year"])
        conclusive = dated[dated["status"].isin(["Repaired", "Failed"])]
        rates = conclusive.groupby("year")["status"].apply(lambda values: (values == "Repaired").mean() * 100)
        if len(rates) >= 2:
            first, last = rates.iloc[0], rates.iloc[-1]
            direction = "higher" if last > first else "lower" if last < first else "unchanged"
            tips.append(
                f"The recorded success rate was {direction} in {rates.index[-1]} than in "
                f"{rates.index[0]} ({first:.0f}% vs {last:.0f}%)."
            )
    return tips[:5] or ["Not enough non-missing data to generate insights."]
