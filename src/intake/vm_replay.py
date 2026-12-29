"""Replay the synthetic VM request across two sequential Python processes."""

import json
import sqlite3
from concurrent.futures import ProcessPoolExecutor
from contextlib import closing
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

from src.correlation.strategy import SQLiteCorrelationStore
from src.intake.pipeline import process_message

FIXTURE = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "vm_request.json"


def _deliver(database: Path) -> tuple[str, str, str | None]:
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    with closing(SQLiteCorrelationStore(database)) as store:
        # Use the fixture stem as a local mailbox namespace.
        decision = process_message(payload, FIXTURE.stem, store)
    return decision.action, decision.category, decision.duplicate_of


def _deliver_in_new_process(database: Path) -> tuple[str, str, str | None]:
    # Closing this executor joins its only worker before the next delivery.
    with ProcessPoolExecutor(max_workers=1, mp_context=get_context("spawn")) as worker:
        return worker.submit(_deliver, database).result()


def _only_record(database: Path) -> str:
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("SELECT intake_id FROM correlation_records LIMIT 2").fetchall()
    if len(rows) != 1 or not rows[0][0]:
        raise RuntimeError("Expected exactly one identified intake record")
    return rows[0][0]


def replay() -> dict:
    with TemporaryDirectory(prefix="intake-replay-") as directory:
        database = Path(directory).resolve() / "replay.sqlite3"
        first = _deliver_in_new_process(database)
        if first != ("create", "VM Request", None):
            raise RuntimeError("Expected a new VM request on first delivery")
        intake_id = _only_record(database)

        second = _deliver_in_new_process(database)
        if second != ("duplicate", "VM Request", intake_id) or _only_record(database) != intake_id:
            raise RuntimeError("Replay did not reference the original record")

        return {
            "fixture": FIXTURE.name,
            "actions": [first[0], second[0]],
            "records": 1,
            "intake_id": intake_id,
        }


if __name__ == "__main__":
    print(json.dumps(replay()))
