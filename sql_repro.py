"""Reproduce the synthetic SQLite query-plan and rollback demonstration."""
import argparse
import json
from pathlib import Path
import sqlite3
from statistics import median
from time import perf_counter_ns

QUERY = """
SELECT count(*) AS open_claims, sum(amount_cents) AS total_cents
FROM claims
WHERE customer_id = ? AND status = ?
"""
PARAMS = (42, "open")


def run():
    with sqlite3.connect(":memory:") as db:
        db.execute("CREATE TABLE claims (customer_id INTEGER, status TEXT, amount_cents INTEGER)")
        db.executemany("INSERT INTO claims VALUES (?, ?, ?)", (
            (i % 997, "open" if i % 3 == 0 else "closed", 100 + i % 20000)
            for i in range(120_000)
        ))
        db.commit()
        def measure():
            plan = [row[3] for row in db.execute("EXPLAIN QUERY PLAN " + QUERY, PARAMS)]
            result = db.execute(QUERY, PARAMS).fetchone()
            timings = []
            for _ in range(31):
                start = perf_counter_ns()
                assert db.execute(QUERY, PARAMS).fetchone() == result
                timings.append((perf_counter_ns() - start) / 1_000_000)
            return {"plan": plan, "result": list(result), "median_ms": round(median(timings), 4)}

        before = measure()
        db.execute("BEGIN")
        db.execute("CREATE INDEX claims_customer_status_amount ON claims(customer_id, status, amount_cents)")
        after = measure()
        db.rollback()
        restored = measure()
        assert "SCAN claims" in before["plan"][0]
        assert "SEARCH claims USING COVERING INDEX" in after["plan"][0]
        assert before["result"] == after["result"] == restored["result"]
        assert restored["plan"] == before["plan"]
        return {
            "dataset": "deterministic synthetic claims; no customer data",
            "engine": f"SQLite {sqlite3.sqlite_version}, in memory",
            "rows": 120_000,
            "measured_runs_per_phase": 31,
            "query": QUERY.strip(),
            "parameters": PARAMS,
            "result_columns": ["open_claims", "total_cents"],
            "baseline": before, "indexed": after, "rolled_back": restored,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    receipt = json.dumps(run(), indent=2) + "\n"
    if args.output:
        args.output.write_text(receipt, encoding="utf-8", newline="\n")
    else:
        print(receipt, end="")
