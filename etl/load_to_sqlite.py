"""
ETL demo: CSV de socios → SQLite + scoring.
Uso: python etl/load_to_sqlite.py [ruta_csv]
"""
from __future__ import annotations

import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "db" / "mora_demo.db"
DEFAULT_CSV = ROOT / "data" / "demo_socios.csv"
FALLBACK = ROOT.parent / "dataset_test_temporal.csv"


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS socios_raw (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id TEXT NOT NULL,
            fecha_corte TEXT,
            payload TEXT NOT NULL,
            loaded_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_socios_cliente ON socios_raw(cliente_id);

        CREATE TABLE IF NOT EXISTS scoring_resultados (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente_id TEXT NOT NULL,
            prob_mora_futura REAL,
            pred_mora_futura INTEGER,
            nivel_riesgo TEXT,
            accion TEXT,
            rank_riesgo INTEGER,
            payload TEXT NOT NULL,
            scored_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_scoring_nivel ON scoring_resultados(nivel_riesgo);
        """
    )
    conn.commit()


def load_csv_to_raw(conn: sqlite3.Connection, csv_path: Path) -> int:
    df = pd.read_csv(csv_path)
    now = datetime.now().isoformat(timespec="seconds")
    rows = []
    for _, row in df.iterrows():
        cliente = str(row.get("cliente_id", ""))
        fecha = str(row.get("fecha_corte", ""))
        rows.append((cliente, fecha, row.to_json(), now))
    conn.execute("DELETE FROM socios_raw")
    conn.executemany(
        "INSERT INTO socios_raw (cliente_id, fecha_corte, payload, loaded_at) VALUES (?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    return len(rows)


def save_scoring(conn: sqlite3.Connection, scored: pd.DataFrame) -> int:
    now = datetime.now().isoformat(timespec="seconds")
    conn.execute("DELETE FROM scoring_resultados")
    records = []
    for _, row in scored.iterrows():
        records.append(
            (
                str(row["cliente_id"]),
                float(row["prob_mora_futura"]),
                int(row["pred_mora_futura"]),
                str(row["nivel_riesgo"]),
                str(row["accion"]),
                int(row["rank_riesgo"]),
                row.to_json(),
                now,
            )
        )
    conn.executemany(
        """
        INSERT INTO scoring_resultados (
            cliente_id, prob_mora_futura, pred_mora_futura, nivel_riesgo,
            accion, rank_riesgo, payload, scored_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        records,
    )
    conn.commit()
    return len(records)


def run_scoring_pipeline(csv_path: Path) -> None:
    sys.path.insert(0, str(ROOT))
    from predict import MoraPredictor

    df = pd.read_csv(csv_path)
    scored = MoraPredictor().score(df)
    conn = get_connection()
    init_schema(conn)
    n_raw = load_csv_to_raw(conn, csv_path)
    n_scored = save_scoring(conn, scored)
    print(f"SQLite: {DB_PATH}")
    print(f"  socios_raw: {n_raw} filas")
    print(f"  scoring_resultados: {n_scored} filas")


def main() -> None:
    csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CSV
    if not csv_path.exists():
        csv_path = FALLBACK
    if not csv_path.exists():
        print(f"No se encontró CSV: {DEFAULT_CSV} ni {FALLBACK}")
        sys.exit(1)
    run_scoring_pipeline(csv_path)


if __name__ == "__main__":
    main()
