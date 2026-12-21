"""Archive paid partial visits after a verified throttle stopped concurrent arms."""

import argparse
import sqlite3
from contextlib import closing
from pathlib import Path

from scripts import run_experiment as meter


def archive(db):
    with db:
        db.execute("BEGIN EXCLUSIVE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS interrupted AS SELECT *,0 AS attempt FROM receipts WHERE 0"
        )
        before = meter.spent(db)
        active = db.execute(
            "SELECT model,case_id,phase FROM experiments WHERE trace IS NULL"
        ).fetchall()
        rejected = 0
        for model, cid, phase in active:
            if phase not in {"prEval", "prGuard"} or model not in {
                f"lab-prEval-{x}" for x in "BMEL"
            } | {"lab-prGuard-safety"}:
                raise ValueError("Unexpected incomplete visit")
            payments = db.execute(
                "SELECT status,http_status,cost_nusd,cache_adjusted_nusd FROM receipts WHERE model=? AND case_id=? AND phase=?",
                (model, cid, phase),
            ).fetchall()
            for status, code, cost, discount in payments:
                if status == "rejected" and code == 429 and cost == discount == 0:
                    rejected += 1
                elif status != "settled" or code != 200 or not (0 <= discount <= cost):
                    raise ValueError("Resolve unknown usage first")
        if not rejected:
            raise ValueError("No verified throttle")
        attempt = db.execute(
            "SELECT coalesce(max(attempt),0)+1 FROM interrupted"
        ).fetchone()[0]
        archived = db.execute(
            "INSERT INTO interrupted SELECT r.*,? FROM receipts r JOIN experiments e USING(model,case_id,phase) WHERE e.trace IS NULL",
            (attempt,),
        ).rowcount
        moved = db.execute(
            "DELETE FROM receipts WHERE (model,case_id,phase) IN (SELECT model,case_id,phase FROM experiments WHERE trace IS NULL)"
        ).rowcount
        count = db.execute("DELETE FROM experiments WHERE trace IS NULL").rowcount
        if count != len(active) or moved != archived or meter.spent(db) != before:
            raise ValueError("Archive mismatch")
        return count, moved, before


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    args = parser.parse_args()
    with (
        meter.ledger_lock(args.root, exclusive=True) as path,
        closing(sqlite3.connect(path)) as conn,
    ):
        print(archive(conn))
