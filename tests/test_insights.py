import json
from insights import generate_insights, insights_to_markdown


def all_text(result):
    return " ".join([result["headline"]] + [line for values in result["sections"].values() for line in values])


def test_ords_outcomes_and_counts_are_interpreted_correctly():
    result = generate_insights(
        {"total_records": 200, "outcomes": {"Fixed": 100, "Repairable": 20, "End of life": 60, "Unknown": 20}},
        {"Battery": 60, "Screen": 44, "Charging port": 31, "Keyboard": 22, "Software": 18},
        {"Spare parts unavailable": 25, "Cost too high": 18}, "Laptops"
    )
    text = all_text(result)
    assert result["has_data"]
    assert "Battery" in text and "34%" in text and "63%" in text
    assert "repairable" in text.lower() and "unknown" in text.lower()
    assert "Spare parts unavailable" in text
    json.dumps(result)
    assert insights_to_markdown(result).startswith("**")


def test_repairable_and_unknown_are_excluded_from_success_rate():
    result = generate_insights(
        {"total_records": 10, "outcomes": {"Fixed": 3, "End of life": 2, "Repairable": 4, "Unknown": 1}},
        None, None, "Phones"
    )
    assert "60%" in all_text(result)


def test_empty_and_malformed_inputs_do_not_crash():
    for args in [(), (None, None, None, None), ({}, {}, {}, ""), ("junk", 5, object(), "A")]:
        result = generate_insights(*args)
        assert isinstance(result["headline"], str)
        insights_to_markdown(result)


def test_unknown_fault_labels_are_excluded_and_reported():
    result = generate_insights({"total_records": 50}, {"Battery": 10, "unknown": 5, "": 3}, None, "A")
    text = " ".join(result["sections"]["common_problems"])
    assert "unknown or blank" in text and "10 cases, 100%" in text


def test_ties_and_multiple_mentions_are_not_misrepresented():
    tied = generate_insights(None, {"Battery": 5, "Screen": 5}, None, "A")
    assert "tied" in tied["sections"]["common_problems"][0]
    mentions = generate_insights({"total_records": 10}, {"Battery": 8, "Screen": 7, "Port": 5}, None, "A")
    assert any("mentions, not of devices" in line for line in mentions["sections"]["common_problems"])


def test_all_category_limit_and_reported_rate():
    result = generate_insights({"repair_rate": 0.4}, {"Battery": 2}, None, None)
    assert result["category"] == "all product categories"
    assert "40%" in result["headline"]
    assert any("pooled" in line for line in result["sections"]["limitations"])


def test_dashboard_adapter_input_contract_for_ords_outcomes():
    result = generate_insights(
        {"total_records": 5, "outcomes": {"Fixed": 1, "End of life": 1, "Repairable": 2, "Unknown": 1}},
        {"Battery": 2},
        {"Spare parts not available": 1},
        "Laptop",
    )
    text = all_text(result)
    assert "50%" in text
    assert "repairable" in text.lower()
