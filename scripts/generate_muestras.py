"""
Genera CSV de prueba en muestras_para_carga/ (NO se cargan solos en la app).
Uso: python scripts/generate_muestras.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from predict import MoraPredictor  # noqa: E402

OUT_DIR = ROOT / "muestras_para_carga"
SOURCES = [
    ROOT / "data" / "demo_socios.csv",
    ROOT.parent / "dataset_test_temporal.csv",
]


def pick_diverse(df: pd.DataFrame, scored: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    m = df.merge(
        scored[["cliente_id", "nivel_riesgo", "prob_mora_futura"]],
        on="cliente_id",
        how="inner",
    )
    parts = []
    for nivel in ["Muy alto", "Alto", "Medio", "Bajo"]:
        sub = m[m["nivel_riesgo"] == nivel].sort_values("prob_mora_futura", ascending=False)
        parts.append(sub.head(4))
    sample = pd.concat(parts).drop_duplicates(subset=["cliente_id"]).head(n)
    if len(sample) < n:
        extra = m[~m["cliente_id"].isin(sample["cliente_id"])].head(n - len(sample))
        sample = pd.concat([sample, extra])
    return df[df["cliente_id"].isin(sample["cliente_id"])].copy()


def main() -> None:
    src = next((p for p in SOURCES if p.exists()), None)
    if src is None:
        print("No hay CSV fuente. Copia dataset_test_temporal.csv o data/demo_socios.csv")
        sys.exit(1)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Leyendo {src} …")
    df = pd.read_csv(src)
    predictor = MoraPredictor()

    # Muestra pequeña para subir en la hackathon (15 socios, 4 por nivel)
    sample = pick_diverse(df, predictor.score(df.head(2000) if len(df) > 2000 else df), n=15)
    sample.to_csv(OUT_DIR / "socios_para_scoring.csv", index=False)

    # Referencia: qué predice el modelo (solo lectura, no subir obligatorio)
    ref = predictor.score(sample)
    ref.to_csv(OUT_DIR / "resultados_esperados_referencia.csv", index=False)

    # Mini lote (5 filas) para prueba rápida
    mini = sample.head(5)
    mini.to_csv(OUT_DIR / "socios_mini_5.csv", index=False)

    # Guía
    (OUT_DIR / "LEEME.txt").write_text(
        """Archivos para cargar MANUALMENTE en el dashboard
================================================

1. streamlit run app/streamlit_app.py
2. Menu: Cargar datos
3. Subir: socios_para_scoring.csv  (o socios_mini_5.csv para prueba rapida)
4. Clic: Ejecutar scoring

resultados_esperados_referencia.csv = lo que el modelo deberia dar (comparar).

Regenerar archivos:
  python scripts/generate_muestras.py
""",
        encoding="utf-8",
    )

    print(f"\nListo: {OUT_DIR}")
    print("  socios_para_scoring.csv     <- SUBE ESTE en la app")
    print("  socios_mini_5.csv           <- prueba rapida (5 socios)")
    print("  resultados_esperados_referencia.csv")
    print("\nDistribución esperada:")
    print(ref["nivel_riesgo"].value_counts().to_string())


if __name__ == "__main__":
    main()
