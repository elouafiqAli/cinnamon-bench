"""Opt-in transport for transient failures. Keep each unknown request reserved in full."""

import time

from scripts import luna_dialogue_run as run
from scripts import luna_lab as lab


def book_retry(db, model, cid, phase, route, ms):
    """Current pending receipt covers the retry. Preserve the failed attempt separately."""
    amount = lab.meter.maximum_cost(route)
    with db:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS interrupted AS SELECT *,0 AS attempt FROM receipts WHERE 0"
        )
        before = lab.meter.spent(db)
        if before + amount > min(lab.Transport.cap_nusd, lab.meter.CAP):
            raise lab.meter.StopRun("budget")
        index = db.execute(
            "SELECT coalesce(max(attempt),0)+1 FROM interrupted"
        ).fetchone()[0]
        n = db.execute(
            """INSERT INTO interrupted SELECT *,? FROM receipts
            WHERE model=? AND phase=? AND case_id=? AND status='pending' AND reserved_nusd=?""",
            (index, model, phase, cid, amount),
        ).rowcount
        run.require(n == 1, "Unknown dispatch")
        db.execute(
            "UPDATE interrupted SET status='held',latency_ms=? WHERE attempt=?",
            (ms, index),
        )
        run.require(lab.meter.spent(db) == before + amount, "Lost reservation")


class ResilientStudy(run.Study):
    def transaction(self, phase, key, cid, perform, route=lab.LOW, send=None):
        def generate(model, messages, tools):
            for attempt in range(3):
                started = time.perf_counter()
                try:
                    if send is None:
                        return lab.wire.generate("low", messages, tools)
                    return send(model, messages, tools)
                except Exception as exc:
                    # Leave HTTP rejections and provider-specific policy to the standard meter.
                    if (
                        getattr(exc, "status", None) is not None
                        or attempt == 2
                        or self.stop.is_set()
                    ):
                        raise
                    ms = max(0.001, (time.perf_counter() - started) * 1000)
                    with self.db() as db:
                        book_retry(db, model, cid, phase, route, ms)
                    print(
                        "HELD",
                        phase,
                        key,
                        type(exc).__name__,
                        type(exc.__cause__).__name__,
                        flush=True,
                    )
                    if self.stop.wait(2**attempt):
                        raise
            raise RuntimeError("Retry limit")

        return super().transaction(phase, key, cid, perform, route, generate)


# The parent and multiprocessing spawn workers both execute this entry point.
if __name__ in ("__main__", "__mp_main__"):
    import os

    os.umask(0o077)
    run.Study = ResilientStudy
    if __name__ == "__main__":
        run.main()
