"""Exporta el almacén en estrella y los resultados del modelo a CSV para Power BI.

Uso:  python -m src.exportar_powerbi
Salida: powerbi/datos/*.csv (UTF-8, punto decimal). El proyecto Power BI
(powerbi/SunshineGarden_CD2.pbip) lee estos archivos con el parámetro CarpetaDatos.
"""
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.alerta import semaforo

OUT = Path("powerbi/datos")
MESES = {2: "Feb", 3: "Mar", 4: "Abr", 5: "May", 6: "Jun", 7: "Jul", 8: "Ago", 9: "Sep", 10: "Oct", 11: "Nov"}
DIAS = {0: "Lun", 1: "Mar", 2: "Mié", 3: "Jue", 4: "Vie", 5: "Sáb", 6: "Dom"}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect("data/sunshine_dw.sqlite")
    q = lambda s: pd.read_sql(s, con)
    proc = Path("data/processed")
    rm = json.loads((proc / "resumen_modelo.json").read_text(encoding="utf-8"))

    # ---- dimensiones
    q("select * from dim_centro").to_csv(OUT / "dim_centro.csv", index=False)
    seg = pd.read_csv(proc / "perfil_alumno_segmento.csv", usecols=["alumno_id", "segmento_nombre"])
    al = q("select * from dim_alumno").merge(seg, on="alumno_id", how="left")
    al["segmento_nombre"] = al["segmento_nombre"].fillna("Sin perfil (pocos días)")
    al["portal"] = al.usa_portal.map({1: "Usa portal", 0: "No usa portal"})
    al["rango_distancia"] = pd.cut(al.distancia_km, [0, 1, 2, 3, 5, 8, 100],
                                   labels=["<1 km", "1-2 km", "2-3 km", "3-5 km", "5-8 km", ">8 km"],
                                   include_lowest=True).astype(str)
    al.drop(columns=["activo"]).to_csv(OUT / "dim_alumno.csv", index=False)
    f = q("select * from dim_fecha")
    f["mes_nombre"] = f.mes.map(MESES).fillna("Otro")
    f["dia_nombre"] = f.dia_semana.map(DIAS)
    f.to_csv(OUT / "dim_fecha.csv", index=False)

    # ---- hechos
    fa = q("select * from fact_asistencia")
    fa["ausente"] = (fa.estado == "A").astype(int)
    fa["tarde"] = (fa.estado == "T").astype(int)
    fa["motivo"] = fa["motivo"].fillna("")
    fa.to_csv(OUT / "fact_asistencia.csv", index=False)

    # alumno-mes con la probabilidad del modelo en 2026 (entrenado solo con 2024-2025, como en el notebook)
    dm = pd.read_csv(proc / "dataset_modelo.csv")
    num = ["tasa_ausencia", "tasa_tardanza", "aus_injustificadas", "aus_lunes_viernes", "racha_max_aus",
           "tasa_ausencia_mes_ant", "tasa_ausencia_acum", "meses_cronico_previos", "cronico_mes",
           "lluvia_mm_mes", "dias_lluvia_fuerte", "mes", "grado", "edad_meses", "num_hermanos", "distancia_km",
           "tiene_telefono", "usa_portal"]
    cat = ["zona", "jornada", "sexo", "parentesco", "nivel_educativo", "ocupacion", "medio_transporte"]
    prep = ColumnTransformer([("num", Pipeline([("imp", SimpleImputer(strategy="median", add_indicator=True)),
                                                ("esc", StandardScaler())]), num),
                              ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat)])
    C = rm["mejores_parametros"]["Regresión Logística"]["C"]
    lr = Pipeline([("prep", prep), ("clf", LogisticRegression(class_weight="balanced", max_iter=2000, C=C))])
    tr, te = dm[dm.anio <= 2025], dm[dm.anio == 2026].copy()
    lr.fit(tr[num + cat], tr["cronico_mes_siguiente"])
    te["probabilidad"] = lr.predict_proba(te[num + cat])[:, 1]
    ua, ur = rm["umbrales_f1"]["Regresión Logística"], rm["umbrales_rojo"]["Regresión Logística"]
    te["semaforo"] = [semaforo(p, ua, ur) for p in te.probabilidad]
    am = q("select * from agg_alumno_mes").merge(te[["alumno_id", "anio", "mes", "probabilidad", "semaforo"]],
                                                on=["alumno_id", "anio", "mes"], how="left")
    am["mes_nombre"] = am.mes.map(MESES)
    am.to_csv(OUT / "fact_alumno_mes.csv", index=False)

    r = pd.read_csv(proc / "riesgo_cierre_octubre_2026.csv")
    r = r.rename(columns={"prob": "probabilidad"})[["alumno_id", "centro_id", "mes", "mes_pronosticado", "tasa_ausencia",
                                                    "probabilidad", "semaforo", "motivos", "accion_recomendada",
                                                    "resultado_real"]]
    r["orden_semaforo"] = r.semaforo.map({"Rojo": 1, "Amarillo": 2, "Verde": 3})
    r.to_csv(OUT / "fact_riesgo_octubre.csv", index=False)

    # ---- tablas de resultados del modelo (sin relación)
    m = pd.read_csv(proc / "metricas_test_2026.csv")
    m = m.rename(columns={"Precisión": "Precision", "ROC-AUC": "ROC_AUC", "PR-AUC": "PR_AUC",
                          "% alumnos marcados": "Pct_marcados"})
    m["Pct_marcados"] = m["Pct_marcados"] / 100
    m["orden"] = range(1, len(m) + 1)
    m[["orden", "Modelo", "Umbral", "Recall", "Precision", "F1", "ROC_AUC", "PR_AUC", "Pct_marcados",
       "VP", "FP", "FN", "VN"]].to_csv(OUT / "metricas_modelos.csv", index=False)
    cap = pd.read_csv(proc / "captura_por_tamano_lista.csv")
    cap.columns = ["lista_pct", "captura_modelo", "captura_azar", "precision_lista"]
    cap[["captura_modelo", "captura_azar", "precision_lista"]] /= 100
    cap.to_csv(OUT / "ganancia_lista.csv", index=False)
    imp = pd.read_csv(proc / "importancia_permutacion.csv")
    imp.columns = ["variable", "caida_pr_auc"]
    imp.head(12).to_csv(OUT / "importancia_variables.csv", index=False)
    s = pd.read_csv(proc / "segmentos_kmeans.csv")
    s.to_csv(OUT / "segmentos.csv", index=False)
    print("CSV para Power BI →", OUT, sorted(p.name for p in OUT.glob("*.csv")))


if __name__ == "__main__":
    main()
