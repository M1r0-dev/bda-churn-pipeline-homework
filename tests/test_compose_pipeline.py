"""Public Compose wrapper contract with a fake transactional database boundary."""

import unittest
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import compose_pipeline


METRICS = {
    "threshold": 0.5,
    "val_auc": 0.81, "val_f1": 0.71, "val_precision": 0.61, "val_recall": 0.91,
    "test_auc": 0.82, "test_f1": 0.72, "test_precision": 0.62, "test_recall": 0.92,
}


class FakeConnection:
    def __init__(self, rows):
        self.rows = rows
        self.pending = rows.copy()
        self.statements = []
        self.fail_on_insert = None

    def __enter__(self):
        return self

    def __exit__(self, error_type, error, traceback):
        if error_type is None:
            self.rows.clear()
            self.rows.update(self.pending)
        return False

    def execute(self, query, params=None):
        self.statements.append((query, params))
        if "INSERT INTO model_metrics" in query:
            if self.fail_on_insert == params[0]:
                raise RuntimeError("write failed")
            split, auc, f1, precision, recall, threshold = params
            if split in self.pending and "ON CONFLICT (split) DO UPDATE" not in query:
                raise RuntimeError("duplicate key")
            self.pending[split] = (auc, f1, precision, recall, threshold)
        return self


class ComposePipelineTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict("os.environ", {
            "PGHOST": "db", "PGDATABASE": "churn", "PGUSER": "churn",
            "PGPASSWORD": "test-password",
        })
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_publishes_actual_train_metrics_for_each_split(self):
        rows = {}
        trained = []
        connections = []

        def train(path):
            trained.append(path)
            return {"metrics": METRICS, "manifest": {}, "artifacts": {}}

        def connect(**kwargs):
            self.assertEqual(len(trained), 1)
            connection = FakeConnection(rows)
            connections.append(connection)
            return connection

        self.assertEqual(compose_pipeline.main(["--config", "demo.json"], trainer=train, connect=connect), 0)
        self.assertEqual(trained, ["demo.json"])
        self.assertEqual(rows, {
            "val": (0.81, 0.71, 0.61, 0.91, 0.5),
            "test": (0.82, 0.72, 0.62, 0.92, 0.5),
        })
        self.assertTrue(any("CREATE TABLE IF NOT EXISTS model_metrics" in sql for sql, _ in connections[0].statements))

    def test_failed_training_never_connects_to_database(self):
        def train(path):
            raise RuntimeError("training failed")

        def connect(**kwargs):
            self.fail("failed training must not attempt publication")

        self.assertEqual(compose_pipeline.main([], trainer=train, connect=connect), 1)

    def test_database_failure_returns_nonzero_and_preserves_previous_metrics(self):
        rows = {"val": (0.1, 0.1, 0.1, 0.1, 0.5), "test": (0.2, 0.2, 0.2, 0.2, 0.5)}

        def connect(**kwargs):
            connection = FakeConnection(rows)
            connection.fail_on_insert = "test"
            return connection

        self.assertEqual(compose_pipeline.main([], trainer=lambda _: {"metrics": METRICS}, connect=connect), 1)
        self.assertEqual(rows, {
            "val": (0.1, 0.1, 0.1, 0.1, 0.5),
            "test": (0.2, 0.2, 0.2, 0.2, 0.5),
        })

    def test_rerun_upserts_current_metrics_without_duplicates(self):
        rows = {}
        updated = {**METRICS, "test_auc": 0.93}

        def connect(**kwargs):
            return FakeConnection(rows)

        self.assertEqual(compose_pipeline.main([], trainer=lambda _: {"metrics": METRICS}, connect=connect), 0)
        self.assertEqual(compose_pipeline.main([], trainer=lambda _: {"metrics": updated}, connect=connect), 0)
        self.assertEqual(rows, {
            "val": (0.81, 0.71, 0.61, 0.91, 0.5),
            "test": (0.93, 0.72, 0.62, 0.92, 0.5),
        })


if __name__ == "__main__":
    unittest.main()
