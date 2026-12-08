"""Puntuación mensual del riesgo de ausentismo crónico (proceso batch al cierre de cada mes).

Uso:
    python -m src.puntuar_mes --anio 2026 --mes 10
    python -m src.puntuar_mes --anio 2026 --mes 10 --sql integracion/carga_riesgo.sql

Lee `data/processed/alumno_mes.csv` (en producción: la misma consulta contra Supabase),
aplica el modelo guardado en `models/modelo_riesgo.joblib` y escribe:
  * data/processed/riesgo_<anio>_<mes>.csv
  * opcional: un archivo SQL idempotente (INSERT ... ON CONFLICT DO UPDATE) para la tabla
    `riesgo_ausentismo` de Sunshine Garden (ver integracion/0001_riesgo_ausentismo.sql).
"""
import argparse
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd

from src.alerta import accion, motivos, semaforo


def puntuar(tabla: pd.DataFrame, art: dict, anio: int, mes: int) -> pd.DataFrame:
    df = tabla[(tabla.anio == anio) & (tabla.mes == mes)].copy()
    if df.empty:
        raise SystemExit(f"No hay registros alumno-mes para {anio}-{mes:02d}")
    df["prob"] = art["pipeline"].predict_proba(df[art["num"] + art["cat"]])[:, 1]
    df["semaforo"] = [semaforo(p, art["umbral"], art["umbral_rojo"]) for p in df.prob]
    df["motivos"] = df.apply(motivos, axis=1)
    df["accion_recomendada"] = df.apply(accion, axis=1)
    df["mes_pronosticado"] = mes + 1
    df["modelo_version"] = art["version"]
    return df.sort_values("prob", ascending=False)


def a_sql(df: pd.DataFrame) -> str:
    def q(v):
        return "'" + str(v).replace("'", "''") + "'"
    filas = [f"({q(r.alumno_id)}, {int(r.anio)}, {int(r.mes_pronosticado)}, {r.prob:.4f}, {q(r.semaforo)}, "
             f"{q(r.motivos)}, {q(r.accion_recomendada)}, {q(r.modelo_version)})" for r in df.itertuples()]
    return ("-- Generado por src/puntuar_mes.py el " + datetime.now(timezone.utc).isoformat(timespec="seconds") + "\n"
            "INSERT INTO riesgo_ausentismo (alumno_ref, anio, mes, probabilidad, semaforo, motivos, accion_recomendada, modelo_version)\nVALUES\n  "
            + ",\n  ".join(filas) +
            "\nON CONFLICT (alumno_ref, anio, mes) DO UPDATE SET probabilidad = EXCLUDED.probabilidad,\n"
            "  semaforo = EXCLUDED.semaforo, motivos = EXCLUDED.motivos, accion_recomendada = EXCLUDED.accion_recomendada,\n"
            "  modelo_version = EXCLUDED.modelo_version, generado_en = now();\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--anio", type=int, required=True)
    ap.add_argument("--mes", type=int, required=True, help="Mes cerrado (2-10); se pronostica el mes siguiente")
    ap.add_argument("--datos", default="data/processed/alumno_mes.csv")
    ap.add_argument("--modelo", default="models/modelo_riesgo.joblib")
    ap.add_argument("--sql", help="Ruta del archivo SQL de carga a generar (opcional)")
    a = ap.parse_args()
    art = joblib.load(a.modelo)
    df = puntuar(pd.read_csv(a.datos), art, a.anio, a.mes)
    salida = Path("data/processed") / f"riesgo_{a.anio}_{a.mes:02d}.csv"
    df[["alumno_id", "centro_id", "anio", "mes", "mes_pronosticado", "prob", "semaforo", "motivos",
        "accion_recomendada", "modelo_version"]].to_csv(salida, index=False)
    print(f"{len(df)} alumnos puntuados con {art['modelo']} ({art['version']}) → {salida}")
    print(df.semaforo.value_counts().to_string())
    if a.sql:
        Path(a.sql).write_text(a_sql(df), encoding="utf-8")
        print("SQL de carga →", a.sql)


if __name__ == "__main__":
    main()
