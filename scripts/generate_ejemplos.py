"""
Genera archivos de ejemplo en data/ejemplos/ para probar el modelo.
Uso: python scripts/generate_ejemplos.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from predict import MoraPredictor  # noqa: E402

OUT_DIR = ROOT / "data" / "ejemplos"
SOURCES = [
    ROOT / "data" / "demo_socios.csv",
    ROOT / "data" / "demo_socios.csv",
    ROOT.parent / "dataset_test_temporal.csv",
]


def pick_diverse_sample(df: pd.DataFrame, scored: pd.DataFrame, n: int = 12) -> pd.DataFrame:
    merged = df.merge(
        scored[["cliente_id", "nivel_riesgo", "prob_mora_futura"]],
        on="cliente_id",
        how="inner",
    )
    picks = []
    for nivel in ["Muy alto", "Alto", "Medio", "Bajo"]:
        sub = merged[merged["nivel_riesgo"] == nivel].sort_values("prob_mora_futura", ascending=False)
        picks.append(sub.head(3))
    sample = pd.concat(picks).drop_duplicates(subset=["cliente_id"]).head(n)
    if len(sample) < n:
        extra = merged[~merged["cliente_id"].isin(sample["cliente_id"])].head(n - len(sample))
        sample = pd.concat([sample, extra])
    return df[df["cliente_id"].isin(sample["cliente_id"])].copy()


def main() -> None:
    src = next((p for p in SOURCES if p.exists()), None)
    if src is None:
        print("No hay CSV fuente. Coloca data/demo_socios.csv")
        sys.exit(1)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(src)
    predictor = MoraPredictor()
    scored_full = predictor.score(df)
    sample_df = pick_diverse_sample(df, scored_full, n=12)
    sample_scored = predictor.score(sample_df)

    sample_df.to_csv(OUT_DIR / "socios_ejemplo.csv", index=False)
    sample_scored.to_csv(OUT_DIR / "resultados_ejemplo.csv", index=False)

    # Una fila plantilla para alta manual (socio ficticio base)
    template = df.iloc[0:1].copy()
    template["cliente_id"] = "MANUAL-000"
    template.to_csv(OUT_DIR / "plantilla_socio_manual.csv", index=False)

    readme = OUT_DIR / "README.md"
    readme.write_text(
        """# Archivos de ejemplo

| Archivo | Descripción |
|---------|-------------|
| `socios_ejemplo.csv` | 12 socios reales (muestra) con perfil transaccional completo |
| `resultados_ejemplo.csv` | Scoring del modelo para esos socios |
| `plantilla_socio_manual.csv` | Fila base para evaluación manual en el dashboard |

Regenerar: `python scripts/generate_ejemplos.py`
""",
        encoding="utf-8",
    )

    print(f"Generado en {OUT_DIR}")
    print(sample_scored["nivel_riesgo"].value_counts().to_string())


if __name__ == "__main__":
    main()
