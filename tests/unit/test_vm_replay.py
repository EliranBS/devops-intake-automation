import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from src.intake import vm_replay


class VMReplayTests(unittest.TestCase):
    def test_cli_starts_fresh_each_time_and_preserves_configured_database(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            sentinel = root / "existing.sqlite3"
            sentinel.write_bytes(b"preserve me")
            env = dict(os.environ, INTAKE_CORRELATION_DB_PATH=str(sentinel))
            env.update(dict.fromkeys(("TEMP", "TMP", "TMPDIR"), str(root)))
            outputs = []
            for _ in range(2):
                result = subprocess.run(
                    [sys.executable, "-m", "src.intake.vm_replay"],
                    cwd=Path(__file__).resolve().parents[2],
                    env=env,
                    capture_output=True,
                    text=True,
                    check=True,
                    timeout=45,
                )
                outputs.append(json.loads(result.stdout))
                self.assertEqual(sentinel.read_bytes(), b"preserve me")
                self.assertEqual(list(root.iterdir()), [sentinel])

            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(outputs[0]["actions"], ["create", "duplicate"])
            self.assertEqual(outputs[0]["records"], 1)
            self.assertEqual(outputs[0]["fixture"], "vm_request.json")
            self.assertTrue(outputs[0]["intake_id"])

    def test_rejects_replay_linked_to_another_record_and_cleans_up(self):
        def wrong_link(database):
            action, category, original = vm_replay._deliver(database)
            return action, category, "other-record" if original else None

        with patch.object(vm_replay, "_deliver_in_new_process", side_effect=wrong_link) as deliver:
            with self.assertRaisesRegex(RuntimeError, "original record"):
                vm_replay.replay()
        self.assertEqual(deliver.call_count, 2)
        self.assertFalse(deliver.call_args.args[0].parent.exists())
