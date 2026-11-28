"""Rule-based insights from supplied repair statistics; no API or model calls."""
from __future__ import annotations
import html
import math
import re
from collections import Counter

SECTION_TITLES = {
    "common_problems": "Most common problems",
    "repair_outcomes": "What the repair outcomes show",
    "repair_barriers": "What gets in the way of repair",
    "repairability": "What this suggests about repairability",
    "limitations": "Limitations of this data",
}
_UNKNOWN = {"", "unknown", "n/a", "na", "none", "nan", "null", "?", "-", "not known", "not recorded"}
_TOTAL_KEYS = ("total_records", "total", "n_records", "records", "num_records", "total_repairs", "n")
_RATE_KEYS = ("repair_rate", "fixed_rate", "success_rate", "success_rate_pct", "fix_rate")


def _num(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) and value >= 0 else None


def _pairs(value):
    if value is None:
        return [], 0
    raw = []
    try:
        if hasattr(value, "to_dict") and hasattr(value, "columns"):
            value = value.to_dict("records")
        if isinstance(value, str):
            value = [value]
        if hasattr(value, "items") and not isinstance(value, list):
            raw = list(value.items())
        else:
            labels = Counter()
            for item in list(value):
                if isinstance(item, (tuple, list)) and len(item) >= 2:
                    raw.append((item[0], item[1]))
                elif isinstance(item, dict):
                    label = next((item[k] for k in ("fault", "problem", "barrier", "outcome", "name", "label", "type") if k in item), None)
                    count = next((item[k] for k in ("count", "n", "total", "records", "value", "frequency") if k in item), None)
                    raw.append((label, count))
                elif isinstance(item, str):
                    labels[item] += 1
            raw.extend(labels.items())
    except Exception:
        return [], 0
    merged, shown, unknown = {}, {}, 0
    for label, count in raw:
        n = _num(count)
        if label is None or n is None or n == 0:
            continue
        label = re.sub(r"\s+", " ", str(label)).strip()
        if label.casefold() in _UNKNOWN:
            unknown += n
            continue
        key = label.casefold()
        merged[key] = merged.get(key, 0) + n
        shown.setdefault(key, label)
    return sorted([(shown[k], n) for k, n in merged.items()],
                  key=lambda x: (-x[1], x[0].casefold())), unknown


def _classify(label):
    s = re.sub(r"\s+", " ", str(label).casefold()).strip()
    if s in _UNKNOWN:
        return "unknown"
    if "repairable" in s:
        return "repairable"
    if "partial" in s:
        return "partial"
    if re.search(r"end.?of.?life|\beol\b|beyond|write.?off|scrap", s):
        return "end"
    if re.search(r"\bnot\b.*(fix|repair)|unfix|unrepair|fail|irrepar", s):
        return "failed"
    if re.search(r"\bfixed\b|\brepaired\b|success|complete|resolved", s):
        return "fixed"
    return "other"


def _pct(n, d):
    if not d:
        return "n/a"
    p = 100 * n / d
    return "<1%" if 0 < p < 1 else f"{int(p + 0.5)}%"


def _count(n):
    return f"{int(n):,}" if float(n).is_integer() else f"{n:,.1f}"


def _outcomes(stats):
    for key in ("outcomes", "repair_outcomes", "outcome_counts"):
        if key in stats:
            pairs, unknown = _pairs(stats[key])
            if unknown:
                pairs.append(("Unknown", unknown))
            return sorted(pairs, key=lambda x: (-x[1], x[0].casefold()))
    aliases = {
        "fixed": "Fixed", "repaired": "Fixed", "partial": "Partially fixed",
        "partially_fixed": "Partially fixed", "not_fixed": "Not fixed",
        "unrepaired": "Not fixed", "not_repaired": "Not fixed", "failed": "Not fixed",
        "end_of_life": "End of life", "eol": "End of life",
        "repairable": "Repairable", "unknown": "Unknown",
    }
    return sorted([(label, _num(stats.get(key))) for key, label in aliases.items()
                   if _num(stats.get(key))], key=lambda x: -x[1])


def _ranked(pairs, noun, plural, total):
    if not pairs:
        return []
    denom = sum(n for _, n in pairs)
    top = pairs[0]
    mentions = total is not None and denom > total
    basis = f"recorded {plural}" if mentions else f"records with a {noun}"
    tied = [x for x in pairs if x[1] == top[1]]
    if len(tied) > 1:
        names = ", ".join(f"‘{x[0]}’" for x in tied[:3])
        line = f"{names} are tied for the most frequently recorded {noun} ({_count(top[1])} each, {_pct(top[1], denom)} of {basis})."
    else:
        line = f"‘{top[0]}’ is the most frequently recorded {noun}: {_count(top[1])} cases, {_pct(top[1], denom)} of {basis}."
    lines = [line]
    if mentions:
        lines.append(f"A record can list more than one {noun}, so these shares are of mentions, not of devices.")
    return lines


def generate_insights(stats=None, faults=None, barriers=None, category=None):
    cat = str(category).strip() if category is not None else ""
    all_categories = cat.casefold() in {"", "all", "all categories", "any", "none", "nan"}
    cat = "all product categories" if all_categories else cat
    sections = {key: [] for key in SECTION_TITLES}
    result = {"category": cat, "headline": "", "sections": sections,
              "section_titles": dict(SECTION_TITLES), "has_data": False, "warnings": []}
    try:
        s = {re.sub(r"[\s\-]+", "_", str(k).strip().lower()): v for k, v in dict(stats or {}).items()}
        total = next((_num(s[k]) for k in _TOTAL_KEYS if k in s and _num(s[k]) is not None), None)
        fp, fu = _pairs(faults)
        bp, bu = _pairs(barriers)
        outcomes = _outcomes(s)
        if faults is not None and not fp:
            result["warnings"].append("No usable fault data was supplied.")
        if barriers is not None and not bp:
            result["warnings"].append("No usable barrier data was supplied.")
        if fp:
            sections["common_problems"] = _ranked(fp, "fault", "faults", total)
            if fu:
                sections["common_problems"].append(f"{_count(fu)} records have an unknown or blank fault and are not counted above.")
        fixed = sum(n for label, n in outcomes if _classify(label) == "fixed")
        unsuccessful = sum(n for label, n in outcomes if _classify(label) in {"failed", "end"})
        conclusive = fixed + unsuccessful
        if outcomes:
            recorded = sum(n for _, n in outcomes)
            sections["repair_outcomes"].append(
                f"Among {_count(recorded)} records with a recorded outcome: " +
                ", ".join(f"{_pct(n, recorded)} {label.lower()}" for label, n in outcomes[:5]) + "."
            )
            if len(outcomes) > 1 and outcomes[0][1] == outcomes[1][1]:
                sections["repair_outcomes"].append("The two leading outcomes are tied.")
            if total is not None and recorded < total:
                sections["repair_outcomes"].append(f"{_count(total-recorded)} of {_count(total)} records have no outcome value recorded.")
        if bp:
            sections["repair_barriers"] = _ranked(bp, "barrier", "barriers", total)
            sections["repair_barriers"].append("These are the barriers recorded most often; the data does not show whether removing them would have led to a successful repair.")
            if bu:
                sections["repair_barriers"].append(f"{_count(bu)} records have an unknown or blank barrier and are not counted above.")
        reported = None
        for key in _RATE_KEYS:
            n = _num(s.get(key))
            if n is not None and n <= 100:
                reported = n if n <= 1 else n / 100
                break
        share = fixed / conclusive if conclusive else reported
        if share is not None:
            basis = f"{_count(conclusive)} conclusive Fixed/unsuccessful outcomes" if conclusive else "the supplied repair rate"
            sections["repairability"].append(f"In this dataset, {int(share*100+0.5)}% of repair attempts (based on {basis}) ended with the item fixed.")
            partial = sum(n for label, n in outcomes if _classify(label) == "partial")
            if partial:
                sections["repairability"].append(f"A further {_pct(partial, sum(n for _,n in outcomes))} were recorded as partially fixed.")
            if fp and bp:
                sections["repairability"].append(f"The most frequent fault is ‘{fp[0][0]}’ and the most frequent barrier is ‘{bp[0][0]}’. The data lists them side by side but does not show that one causes the other.")
            sections["repairability"].append("Read this as a description of recorded repairs, not a prediction for any single device.")
        has_data = any(sections[k] for k in ("common_problems", "repair_outcomes", "repair_barriers", "repairability"))
        result["has_data"] = has_data
        lim = sections["limitations"]
        if not has_data:
            lim.append("No usable statistics were supplied, so no insights could be generated.")
        else:
            lim.append("These figures describe the repair records in this dataset only. They may not represent all devices or owners.")
            sizes = [x for x in (total, conclusive or None, sum(n for _,n in fp) if fp and total is None else None) if x]
            if sizes and min(sizes) < 30:
                lim.append("The sample is small (fewer than 30 records for some figures), so treat these patterns as indicative only.")
            if not sizes:
                lim.append("The total number of records was not provided, so the sample size could not be checked.")
            missing = [name for name, pairs in (("fault", fp), ("outcome", outcomes), ("barrier", bp)) if not pairs]
            if missing:
                lim.append("No " + " or ".join(missing) + " data was available, so those parts of the picture are missing.")
            if all_categories:
                lim.append("Figures cover several product categories pooled together; select a single category for a more specific view.")
            lim.append("Percentages use only records where the relevant field is filled in. Patterns are associations, not proof of cause.")
        headline = []
        if fp:
            headline.append(f"‘{fp[0][0]}’ is the most commonly recorded fault")
        if conclusive:
            headline.append(f"{int(fixed/conclusive*100+0.5)}% of conclusive outcomes were fixed")
        elif reported is not None:
            headline.append(f"the supplied repair rate is {int(reported*100+0.5)}%")
        if bp:
            headline.append(f"‘{bp[0][0]}’ is the most frequent barrier")
        result["headline"] = f"{cat[0].upper()+cat[1:]}: " + "; ".join(headline) + "." if headline else f"No usable data to summarise for {cat}."
    except Exception as exc:
        result["warnings"].append(f"Insights could not be fully generated ({type(exc).__name__}).")
        result["headline"] = f"Insights are unavailable for {cat}."
    return result


def insights_to_markdown(result, include_limitations=True):
    try:
        lines = [f"**{result.get('headline', '')}**", ""]
        for key, title in result.get("section_titles", SECTION_TITLES).items():
            if key == "limitations" and not include_limitations:
                continue
            items = result.get("sections", {}).get(key) or []
            if items:
                lines.append(f"##### {title}")
                lines.extend(f"- {item}" for item in items)
                lines.append("")
        return "\n".join(lines).strip()
    except Exception:
        return "Insights are unavailable."
