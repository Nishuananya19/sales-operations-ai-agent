
import shutil
import pandas as pd
import pytest

import backend.date_manager as date_manager


@pytest.fixture
def temporary_sales_file(tmp_path, monkeypatch):
    original_file = date_manager.DATA_FILE
    temporary_file = tmp_path / "sales_records.csv"

    shutil.copyfile(original_file, temporary_file)

    monkeypatch.setattr(
        date_manager,
        "DATA_FILE",
        temporary_file
    )

    date_manager.pending_proposals.clear()

    yield temporary_file

    date_manager.pending_proposals.clear()


def test_proposal_and_approval(temporary_sales_file):
    proposal = date_manager.propose_date_change(
        "D-1011",
        "2099-01-01"
    )

    assert proposal["status"] == "Awaiting approval"

    result = date_manager.approve_date_change("D-1011")

    assert result["status"] == "Approved"
    assert result["updated_date"] == "2099-01-01"

    df = pd.read_csv(temporary_sales_file, dtype={"record_id": str})
    record = df[df["record_id"] == "D-1011"].iloc[0]

    assert record["next_follow_up_date"] == "2099-01-01"


def test_rejection_preserves_original_date(temporary_sales_file):
    df = pd.read_csv(temporary_sales_file, dtype={"record_id": str})

    original_date = df.loc[
        df["record_id"] == "D-1011",
        "next_follow_up_date"
    ].iloc[0]

    date_manager.propose_date_change(
        "D-1011",
        "2099-01-01"
    )

    result = date_manager.reject_date_change("D-1011")

    assert result["status"] == "Rejected"

    updated_df = pd.read_csv(
        temporary_sales_file,
        dtype={"record_id": str}
    )

    updated_date = updated_df.loc[
        updated_df["record_id"] == "D-1011",
        "next_follow_up_date"
    ].iloc[0]

    assert updated_date == original_date


def test_invalid_date(temporary_sales_file):
    result = date_manager.propose_date_change(
        "D-1011",
        "not-a-date"
    )

    assert "error" in result


def test_unknown_record(temporary_sales_file):
    result = date_manager.propose_date_change(
        "D-9999",
        "2099-01-01"
    )

    assert "error" in result
