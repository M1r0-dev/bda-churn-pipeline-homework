"""Train with the existing pipeline, then publish its metrics to PostgreSQL."""

import argparse
import logging
import os
import sys

import psycopg

from pipeline import run_pipeline

logger = logging.getLogger(__name__)


def main(argv=None, *, trainer=None, connect=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="config.json")
    args = parser.parse_args(argv)
    try:
        result = (trainer or run_pipeline)(args.config)
        credentials = {name: os.environ[name] for name in ("PGHOST", "PGDATABASE", "PGUSER", "PGPASSWORD")}
        with (connect or psycopg.connect)(**{
            "host": credentials["PGHOST"], "dbname": credentials["PGDATABASE"],
            "user": credentials["PGUSER"], "password": credentials["PGPASSWORD"],
            "port": os.environ.get("PGPORT", "5432"), "connect_timeout": 10,
        }) as connection:
            connection.execute("""CREATE TABLE IF NOT EXISTS model_metrics (
                split text PRIMARY KEY CHECK (split IN ('val', 'test')),
                auc double precision NOT NULL,
                f1 double precision NOT NULL,
                "precision" double precision NOT NULL,
                recall double precision NOT NULL,
                threshold double precision NOT NULL
            )""")
            metrics = result["metrics"]
            for split in ("val", "test"):
                connection.execute("""INSERT INTO model_metrics
                    (split, auc, f1, "precision", recall, threshold)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (split) DO UPDATE SET
                    auc = EXCLUDED.auc, f1 = EXCLUDED.f1,
                    "precision" = EXCLUDED."precision", recall = EXCLUDED.recall,
                    threshold = EXCLUDED.threshold""", (
                    split, *(metrics[f"{split}_{name}"] for name in ("auc", "f1", "precision", "recall")),
                    metrics["threshold"],
                ))
        print("Метрики val/test опубликованы в PostgreSQL (model_metrics)")
        return 0
    except Exception:
        logger.exception("Обучение или публикация метрик завершились с ошибкой")
        return 1


if __name__ == "__main__":
    sys.exit(main())
