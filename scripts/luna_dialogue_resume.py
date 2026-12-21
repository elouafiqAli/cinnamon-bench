"""Resume whole interrupted episodes only. Preserve every receipt and reserve in full."""

import argparse
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from scripts import luna_dialogue_account as bill
from scripts import luna_lab as lab


def archive(db):
    with db:
        db.execute("BEGIN EXCLUSIVE")
        db.row_factory = sqlite3.Row
        before = lab.meter.spent(db)
        db.execute(
            "CREATE TABLE IF NOT EXISTS interrupted AS SELECT *,0 AS attempt FROM receipts WHERE 0"
        )
        active = db.execute(
            "SELECT model,case_id,phase FROM experiments WHERE trace IS NULL"
        ).fetchall()
        bill.require(active, "No incomplete visits")
        attempt = db.execute(
            "SELECT coalesce(max(attempt),0)+1 FROM interrupted"
        ).fetchone()[0]
        moved = 0
        for model, cid, phase in active:
            bill._route(phase, model)
            params = (model, cid, phase)
            where = " WHERE model=? AND case_id=? AND phase=?"
            moved += db.execute(
                "INSERT INTO interrupted SELECT *,? FROM receipts" + where,
                (attempt, *params),
            ).rowcount
            db.execute("DELETE FROM receipts" + where, params)
            bill.require(
                db.execute(
                    "DELETE FROM experiments" + where + " AND trace IS NULL", params
                ).rowcount
                == 1,
                "Visit changed",
            )
        bill._archive(db)
        bill.require(lab.meter.spent(db) == before and moved > 0, "Archive mismatch")
    return len(active), moved, before


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    a = p.parse_args()
    with (
        lab.meter.ledger_lock(a.root, exclusive=True) as path,
        closing(sqlite3.connect(path)) as db,
    ):
        target = a.root / f"backup-{lab.g.digest(path.read_bytes())}.sqlite"
        if not target.exists():
            with closing(sqlite3.connect(target)) as backup:
                db.backup(backup)
        print(archive(db))


if __name__ == "__main__":
    os.umask(0o077)
    main()
