
from pathlib import Path
from datetime import datetime
import pandas as pd


DATA_FILE = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "sales_records.csv"
)

pending_proposals = {}


def propose_date_change(record_id, proposed_date):

    df = pd.read_csv(DATA_FILE, dtype={"record_id": str})

    matching = df[df["record_id"] == record_id]

    if matching.empty:
        return {"error": "Record not found"}

    if len(matching) > 1:
        return {"error": "Duplicate record IDs found"}

    try:
        new_date = datetime.strptime(
            proposed_date, "%Y-%m-%d"
        ).date()
    except ValueError:
        return {
            "error": "Invalid date. Use YYYY-MM-DD format."
        }

    current_date = matching.iloc[0]["next_follow_up_date"]

    if pd.isna(current_date):
        current_date = None
    else:
        current_date = str(current_date)

    if current_date == proposed_date:
        return {
            "error": "The proposed date is already the current date."
        }

    pending_proposals[record_id] = {
        "record_id": record_id,
        "customer_name": matching.iloc[0]["customer_name"],
        "current_date": current_date,
        "proposed_date": new_date.isoformat(),
        "status": "Awaiting approval"
    }

    return pending_proposals[record_id]


def approve_date_change(record_id):

    if record_id not in pending_proposals:
        return {"error": "No pending proposal found"}

    proposal = pending_proposals[record_id]

    df = pd.read_csv(DATA_FILE, dtype={"record_id": str})

    matching = df.index[df["record_id"] == record_id].tolist()

    if len(matching) != 1:
        return {"error": "Record missing or duplicate record IDs"}

    row_index = matching[0]

    current_date = df.at[row_index, "next_follow_up_date"]

    if pd.isna(current_date):
        current_date = None
    else:
        current_date = str(current_date)

    if current_date != proposal["current_date"]:
        return {
            "error": "Current date changed since proposal. Create a new proposal."
        }

    # Update CSV only after approval
    df.at[row_index, "next_follow_up_date"] = proposal["proposed_date"]

    df.to_csv(DATA_FILE, index=False)

    pending_proposals.pop(record_id)

    return {
        "message": "Follow-up date updated successfully",
        "record_id": record_id,
        "customer_name": proposal["customer_name"],
        "previous_date": proposal["current_date"],
        "updated_date": proposal["proposed_date"],
        "status": "Approved"
    }


# Reject a proposed date change
def reject_date_change(record_id):

    if record_id not in pending_proposals:
        return {"error": "No pending proposal found"}

    proposal = pending_proposals.pop(record_id)

    return {
        "message": "Date change rejected. Original date remains unchanged.",
        "record_id": record_id,
        "current_date": proposal["current_date"],
        "status": "Rejected"
    }
