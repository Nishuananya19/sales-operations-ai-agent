
from pathlib import Path
import re
import pandas as pd



DATA_FILE = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "sales_records.csv"
)

PLAYBOOK_FILE = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "sales_playbook.txt"
)

DEFAULT_REFERENCE_DATE = "2026-12-11"
DECEMBER_START = "2026-12-01"




def load_sales_data():
    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Sales data file not found: {DATA_FILE}"
        )

    df = pd.read_csv(
        DATA_FILE,
        dtype={
            "record_id": str,
            "customer_id": str,
            "owner_id": str
        }
    )

    return df


def parse_reference_date(reference_date):
    try:
        return pd.to_datetime(
            reference_date or DEFAULT_REFERENCE_DATE,
            errors="raise"
        ).normalize()
    except (ValueError, TypeError):
        raise ValueError(
            "Invalid reference date. Use YYYY-MM-DD."
        )


def is_open_opportunity(df):
    stages = (
        df["deal_stage"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.lower()
    )

    return ~stages.isin(["won", "lost"])


def clean_records(df):
    return (
        df.astype(object)
        .where(pd.notna(df), "")
        .to_dict(orient="records")
    )



def get_sales_summary():

    df = load_sales_data()

    values = pd.to_numeric(
        df["deal_value_inr"],
        errors="coerce"
    )

    valid_values = values.dropna()

    return {
        "total_records": int(len(df)),
        "columns": list(df.columns),
        "deal_stages": sorted(
            df["deal_stage"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        ),
        "total_deal_value": int(valid_values.sum()),
        "valid_deal_value_records": int(len(valid_values)),
        "invalid_deal_value_records": int(values.isna().sum()),
        "currency": "INR"
    }



def get_overdue_follow_ups(
    reference_date=DEFAULT_REFERENCE_DATE
):

    df = load_sales_data()
    reference_date = parse_reference_date(reference_date)

    df["next_follow_up_date"] = pd.to_datetime(
        df["next_follow_up_date"],
        errors="coerce"
    )

    open_records = df[
        is_open_opportunity(df)
    ].copy()

    overdue = open_records[
        open_records["next_follow_up_date"].notna()
        & (
            open_records["next_follow_up_date"]
            < reference_date
        )
    ].copy()

    overdue = overdue[
        [
            "record_id",
            "customer_name",
            "owner_name",
            "deal_stage",
            "deal_value_inr",
            "next_follow_up_date"
        ]
    ]

    overdue["next_follow_up_date"] = (
        overdue["next_follow_up_date"]
        .dt.strftime("%Y-%m-%d")
    )

    return clean_records(overdue)


def get_missing_follow_up_dates():

    df = load_sales_data()

    df["next_follow_up_date"] = pd.to_datetime(
        df["next_follow_up_date"],
        errors="coerce"
    )

    missing = df[
        is_open_opportunity(df)
        & df["next_follow_up_date"].isna()
    ][
        [
            "record_id",
            "customer_name",
            "owner_name",
            "deal_stage",
            "deal_value_inr"
        ]
    ].copy()

    return clean_records(missing)




def get_salesperson_performance_report(
    reference_date=DEFAULT_REFERENCE_DATE
):

    df = load_sales_data()
    reference_date = parse_reference_date(reference_date)

    omissions = []

    
    targets = df[
        df["target_month"].astype(str).str.strip()
        == "2026-12"
    ].copy()

    targets["monthly_target_inr"] = pd.to_numeric(
        targets["monthly_target_inr"],
        errors="coerce"
    )

    valid_targets = targets[
        targets["owner_name"].notna()
        & (
            targets["owner_name"]
            .astype(str)
            .str.strip() != ""
        )
        & targets["monthly_target_inr"].notna()
        & (targets["monthly_target_inr"] > 0)
    ].copy()

    for _, row in targets.iterrows():

        if (
            pd.isna(row["owner_name"])
            or not str(row["owner_name"]).strip()
            or pd.isna(row["monthly_target_inr"])
            or row["monthly_target_inr"] <= 0
        ):
            omissions.append({
                "record_id": row["record_id"],
                "reason": "Missing owner or valid December target"
            })

    # Check for conflicting targets
    target_conflicts = []

    for owner, group in valid_targets.groupby("owner_name"):

        unique_targets = (
            group["monthly_target_inr"].unique()
        )

        if len(unique_targets) > 1:
            target_conflicts.append({
                "owner_name": owner,
                "targets_found": unique_targets.tolist(),
                "reason": "Conflicting monthly target values"
            })

    valid_owners = {
        owner
        for owner, group in valid_targets.groupby("owner_name")
        if group["monthly_target_inr"].nunique() == 1
    }

    target_summary = (
        valid_targets[
            valid_targets["owner_name"].isin(valid_owners)
        ][
            ["owner_name", "monthly_target_inr"]
        ]
        .drop_duplicates(subset=["owner_name"])
    )

    df["last_interaction_date"] = pd.to_datetime(
        df["last_interaction_date"],
        errors="coerce"
    )

    df["deal_value_inr"] = pd.to_numeric(
        df["deal_value_inr"],
        errors="coerce"
    )

    won = df[
        df["deal_stage"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.lower() == "won"
    ].copy()

    missing_interaction_dates = won[
        won["last_interaction_date"].isna()
    ]

    for _, row in missing_interaction_dates.iterrows():
        omissions.append({
            "record_id": row["record_id"],
            "reason": "Won record has missing or invalid interaction date"
        })

    eligible_wins = won[
        won["last_interaction_date"].notna()
        & (
            won["last_interaction_date"]
            >= pd.Timestamp(DECEMBER_START)
        )
        & (
            won["last_interaction_date"]
            <= reference_date
        )
    ].copy()

    eligible_wins = eligible_wins.drop_duplicates(
        subset=["record_id"],
        keep="first"
    )

    for _, row in eligible_wins.iterrows():

        if (
            pd.isna(row["owner_name"])
            or not str(row["owner_name"]).strip()
        ):
            omissions.append({
                "record_id": row["record_id"],
                "reason": "Won record has no assigned owner"
            })

        if pd.isna(row["deal_value_inr"]):
            omissions.append({
                "record_id": row["record_id"],
                "reason": "Won record has missing or invalid deal value"
            })

    eligible_wins = eligible_wins[
        eligible_wins["owner_name"].notna()
        & (
            eligible_wins["owner_name"]
            .astype(str)
            .str.strip() != ""
        )
        & eligible_wins["deal_value_inr"].notna()
    ]

    won_summary = (
        eligible_wins.groupby("owner_name")
        .agg(
            won_value_inr=("deal_value_inr", "sum"),
            contributing_record_ids=(
                "record_id",
                lambda ids: ids.tolist()
            )
        )
        .reset_index()
    )

    # Combine targets and Won values
    performance = target_summary.merge(
        won_summary,
        on="owner_name",
        how="left"
    )

    performance["won_value_inr"] = (
        performance["won_value_inr"].fillna(0)
    )

    performance["contributing_record_ids"] = (
        performance["contributing_record_ids"]
        .apply(
            lambda value:
            value if isinstance(value, list) else []
        )
    )

    performance["achievement_percentage"] = (
        performance["won_value_inr"]
        / performance["monthly_target_inr"]
    ) * 100

    records = clean_records(
        performance[
            [
                "owner_name",
                "monthly_target_inr",
                "won_value_inr",
                "achievement_percentage",
                "contributing_record_ids"
            ]
        ]
    )

    return {
        "reference_date": reference_date.strftime("%Y-%m-%d"),
        "target_month": "2026-12",
        "performance": records,
        "omissions": omissions,
        "target_conflicts": target_conflicts,
        "calculation_note": (
            "last_interaction_date is used as the available "
            "proxy for close date. Won records are counted once "
            "per record ID. Only December wins up to the "
            "reference date are included."
        )
    }


def get_salesperson_performance(
    reference_date=DEFAULT_REFERENCE_DATE
):
    report = get_salesperson_performance_report(
        reference_date
    )

    return report["performance"]



def get_customer_details(customer_name):

    df = load_sales_data()

    customer_name = str(customer_name).strip()

    if not customer_name:
        return {
            "error": "Customer name is required"
        }

    customer = df[
        df["customer_name"].astype(str).str.contains(
            re.escape(customer_name),
            case=False,
            na=False
        )
    ].copy()

    if customer.empty:
        return {
            "error": "Customer not found"
        }

    columns = [
        "record_id",
        "customer_name",
        "owner_name",
        "city",
        "deal_stage",
        "deal_value_inr",
        "last_interaction_date",
        "next_follow_up_date",
        "notes"
    ]

    return clean_records(customer[columns])



def get_playbook():

    if not PLAYBOOK_FILE.exists():
        raise FileNotFoundError(
            f"Playbook file not found: {PLAYBOOK_FILE}"
        )

    with open(
        PLAYBOOK_FILE,
        "r",
        encoding="utf-8"
    ) as file:
        return file.read()


def get_playbook_section(section_number):

    content = get_playbook()

    pattern = (
        rf"(?ms)^\s*{re.escape(str(section_number))}"
        rf"\.\s+.*?(?=^\s*\d{{2}}\.\s+|\Z)"
    )

    match = re.search(pattern, content)

    if not match:
        return None

    return match.group(0).strip()



def get_customer_recommendation(customer_name):

    customer_data = get_customer_details(customer_name)

    if (
        isinstance(customer_data, dict)
        and "error" in customer_data
    ):
        return customer_data

    recommendations = []
    playbook_references = set()
    uncertainties = []

    for customer in customer_data:

        record_id = customer["record_id"]
        name = customer["customer_name"]
        stage = str(
            customer.get("deal_stage") or ""
        ).strip()

        notes = str(customer.get("notes") or "")
        owner = str(
            customer.get("owner_name") or ""
        ).strip()

        follow_up = customer.get("next_follow_up_date")
        deal_value = customer.get("deal_value_inr")

        evidence = (
            f"Record {record_id}: {name}, stage {stage}, "
            f"deal value "
            f"{'₹' + format(deal_value, ',') if deal_value is not None else 'not recorded'}."
        )

        if not owner:
            uncertainties.append(
                f"Record {record_id}: No owner is assigned."
            )

        if not follow_up:
            uncertainties.append(
                f"Record {record_id}: Follow-up date is not recorded."
            )

        if stage.lower() == "new":

            playbook_references.add("01")

            recommendations.append(
                f"{evidence} Confirm customer requirements, "
                "location and timing. (Playbook Section 01)"
            )

            if not owner:
                recommendations.append(
                    f"{evidence} No owner is assigned. "
                    "Flag this opportunity for owner assignment. "
                    "(Playbook Section 01)"
                )

        if stage.lower() not in ["won", "lost"]:

            playbook_references.add("02")

            recommendations.append(
                f"{evidence} Review the next follow-up and its urgency "
                "using overdue duration, stage, value and notes. "
                "(Playbook Section 02)"
            )

        if "qualif" in stage.lower():

            playbook_references.add("03")

            recommendations.append(
                f"{evidence} Review the next step and confirm "
                "requirements and decision timeline if unclear. "
                "(Playbook Section 03)"
            )

        if (
            "proposal" in stage.lower()
            or "negotiat" in stage.lower()
        ):

            playbook_references.add("04")

            recommendations.append(
                f"{evidence} Address the latest recorded note and "
                "ask for a decision update without assuming approval. "
                "(Playbook Section 04)"
            )

        lower_notes = notes.lower()

        has_approval_conflict = (
            "approved" in lower_notes
            and (
                "pending" in lower_notes
                or "not approved" in lower_notes
            )
        )

        if has_approval_conflict:

            playbook_references.add("05")

            recommendations.append(
                f"{evidence} Notes contain conflicting approval "
                "information. Verify the latest status with the "
                "opportunity owner. (Playbook Section 05)"
            )

            uncertainties.append(
                f"Record {record_id}: Approval status is conflicting "
                "and requires owner verification."
            )

    playbook_evidence = {}

    for section in sorted(playbook_references):

        content = get_playbook_section(section)

        if content:
            playbook_evidence[
                f"Section {section}"
            ] = content

    return {
        "customer": customer_name,
        "customer_records": customer_data,
        "recommendations": recommendations,
        "playbook_reference": [
            f"Section {section}"
            for section in sorted(playbook_references)
        ],
        "playbook_evidence": playbook_evidence,
        "uncertainties": uncertainties,
        "playbook_available": bool(playbook_evidence)
    }
