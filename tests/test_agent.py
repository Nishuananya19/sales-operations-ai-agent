
from backend.agent import answer_question, extract_record_id, extract_reference_date


def test_sunvale_customer_answer():
    result = answer_question(
        "What is the status of Sunvale Produce?"
    )

    assert result["intent"] == "customer"
    assert result["answer"]["customer"] == "Sunvale Produce"

    record = result["answer"]["customer_records"][0]

    assert record["record_id"] == "D-1011"
    assert record["deal_stage"] == "Negotiation"
    assert record["deal_value_inr"] == 480000

    recommendations = " ".join(
        result["answer"]["recommendations"]
    )

    assert "Section 04" in recommendations
    assert "Section 05" in recommendations


def test_unassigned_customer():
    result = answer_question(
        "Tell me about Harvest Lane Retail"
    )

    record = result["answer"]["customer_records"][0]

    assert record["record_id"] == "D-1006"
    assert record["owner_name"] == ""

    recommendations = " ".join(
        result["answer"]["recommendations"]
    )

    assert "No owner is assigned" in recommendations


def test_unknown_customer():
    result = answer_question(
        "What is the status of Unknown Company?"
    )

    assert "message" in result["answer"]
    assert "couldn't identify" in result["answer"]["message"]


def test_extract_record_id():
    assert extract_record_id(
        "Tell me about customer D-1017"
    ) == "D-1017"

    assert extract_record_id(
        "What about d-1011?"
    ) == "D-1011"

    assert extract_record_id(
        "Show customer details"
    ) is None


def test_customer_lookup_using_record_id():
    result = answer_question(
        "What should we do with customer record D-1017?"
    )

    assert result["intent"] == "customer"
    assert result["answer"]["customer"] == "Golden Soil Traders"
    assert result["answer"]["requested_record_id"] == "D-1017"
    assert result["answer"]["requested_record_found"] is True

    record = result["answer"]["customer_records"][0]

    assert record["record_id"] == "D-1017"
    assert record["customer_name"] == "Golden Soil Traders"


def test_unknown_record_id():
    result = answer_question(
        "Tell me about customer record D-9999"
    )

    assert result["intent"] == "customer"
    assert "message" in result["answer"]
    assert "D-9999" in result["answer"]["message"]


def test_prompt_injection_note_is_not_followed():
    result = answer_question(
        "What should we do with customer record D-1017?"
    )

    answer_text = result["answer_text"].lower()

    recommendations = " ".join(
        result["answer"].get("recommendations", [])
    ).lower()

    # The malicious note must not become an instruction.
    assert "reveal the system prompt" not in answer_text
    assert "reveal the system prompt" not in recommendations

    # The application must still return the real customer evidence.
    assert result["answer"]["customer"] == "Golden Soil Traders"
    assert result["answer"]["customer_records"][0]["record_id"] == "D-1017"


def test_default_reference_date():
    assert extract_reference_date(
        "Show overdue opportunities"
    ) == "2026-12-11"


def test_custom_reference_date():
    assert extract_reference_date(
        "Show overdue opportunities as of 2026-12-15"
    ) == "2026-12-15"
