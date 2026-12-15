
import re

from backend.data_loader import (
    get_sales_summary,
    get_overdue_follow_ups,
    get_salesperson_performance_report,
    get_missing_follow_up_dates,
    get_customer_recommendation,
    load_sales_data,
)

from backend.llm_service import generate_answer


DEFAULT_REFERENCE_DATE = "2026-12-11"


def extract_reference_date(question):
    """Extract a reference date from the question."""
    match = re.search(r"\b\d{4}-\d{2}-\d{2}\b", question)

    if match:
        return match.group(0)

    return DEFAULT_REFERENCE_DATE


def detect_intent(question):
    """Identify which sales operation the user is asking about."""
    question = question.lower()

    if any(word in question for word in [
        "overdue", "follow-up", "follow up", "missing date"
    ]):
        return "overdue"

    if any(word in question for word in [
        "summary", "total sales", "sales overview"
    ]):
        return "summary"

    if any(word in question for word in [
        "performance", "target", "achievement"
    ]):
        return "performance"

    return "customer"


def extract_record_id(question):
    """Recognize record IDs such as D-1017."""
    match = re.search(
        r"\bD-\d{4}\b",
        question,
        re.IGNORECASE
    )

    if match:
        return match.group(0).upper()

    return None


def extract_customer_name(question):
    """Find a customer by name or by its record ID."""
    df = load_sales_data()
    question_lower = question.lower()

    record_id = extract_record_id(question)

    if record_id:
        matching_records = df[
            df["record_id"].astype(str).str.upper() == record_id
        ]

        if not matching_records.empty:
            customer_name = matching_records.iloc[0]["customer_name"]

            if customer_name:
                return str(customer_name)

    # Otherwise, look for a customer name.
    for customer_name in df["customer_name"].dropna().unique():
        name = str(customer_name).strip()

        if name and name.lower() in question_lower:
            return name

    return None


def answer_question(question):
    """Retrieve evidence and generate an answer."""
    intent = detect_intent(question)
    reference_date = extract_reference_date(question)

    if intent == "overdue":

        overdue_records = get_overdue_follow_ups(reference_date)
        missing_date_records = get_missing_follow_up_dates()

        result = {
            "reference_date": reference_date,
            "overdue_records": overdue_records,
            "missing_follow_up_dates": missing_date_records,
            "playbook_sections": ["02", "05"],
            "explanation": (
                "Overdue records have valid follow-up dates before "
                "the reference date. Missing dates are reported separately."
            ),
        }

    elif intent == "summary":

        result = get_sales_summary()

    elif intent == "performance":

        result = get_salesperson_performance_report(reference_date)

    else:

        record_id = extract_record_id(question)
        customer_name = extract_customer_name(question)

        if customer_name:

            result = get_customer_recommendation(customer_name)

            # Preserve the exact record the user asked about.
            if record_id:
                result["requested_record_id"] = record_id

                matching_records = [
                    record
                    for record in result.get("customer_records", [])
                    if str(record.get("record_id", "")).upper() == record_id
                ]

                result["requested_record_found"] = bool(matching_records)

                if not matching_records:
                    result["record_lookup_message"] = (
                        f"Record {record_id} was not found in the "
                        "retrieved customer records."
                    )

        else:

            message = (
                f"Record {record_id} was not found in the sales dataset."
                if record_id
                else (
                    "I couldn't identify a customer in your question. "
                    "Please include a customer name or record ID, "
                    "such as D-1017."
                )
            )

            return {
                "question": question,
                "intent": intent,
                "reference_date": reference_date,
                "answer_text": message,
                "mode": "rules",
                "simulated": True,
                "model": None,
                "answer": {"message": message},
            }

    ai_result = generate_answer(question, result)

    return {
        "question": question,
        "intent": intent,
        "reference_date": reference_date,
        "answer_text": ai_result["answer_text"],
        "mode": ai_result["mode"],
        "simulated": ai_result["simulated"],
        "model": ai_result.get("model"),
        "answer": result,
    }
