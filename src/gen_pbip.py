"""Genera el modelo semántico (TMDL) del proyecto Power BI a partir de los CSV exportados."""
import sys, uuid
from pathlib import Path
import pandas as pd

ROOT = Path(sys.argv[1])            # carpeta powerbi/
DATA = ROOT / "datos"
SM = ROOT / "SunshineGarden_CD2.SemanticModel"
DEF = SM / "definition"
(DEF / "tables").mkdir(parents=True, exist_ok=True)
CARPETA = sys.argv[2] if len(sys.argv) > 2 else r"C:\Sunshine_Garden_CD2\powerbi\datos\\"

TABLAS = ["dim_centro", "dim_alumno", "dim_fecha", "fact_asistencia", "fact_alumno_mes", "fact_riesgo_octubre",
          "metricas_modelos", "ganancia_lista", "importancia_variables", "segmentos"]
FORMATOS = {"tasa_ausencia": "0.0%", "probabilidad": "0.0%", "Recall": "0.0%", "Precision": "0.0%",
            "Pct_marcados": "0.0%", "captura_modelo": "0.0%", "captura_azar": "0.0%", "precision_lista": "0.0%",
            "tasa_anual": "0.0%", "tasa_temporada_alta": "0.0%", "tasa_temporada_baja": "0.0%",
            "prop_lunes_viernes": "0.0%", "prop_injustificadas": "0.0%", "tasa_tardanza": "0.0%"}
OCULTAS = {"orden", "orden_semaforo"}


def tipo(s: pd.Series, col: str):
    if col == "fecha":
        return "dateTime", "type date"
    if pd.api.types.is_integer_dtype(s):
        return "int64", "Int64.Type"
    if pd.api.types.is_float_dtype(s):
        return "double", "type number"
    return "string", "type text"


def q(name):  # nombre TMDL entre comillas simples si hace falta
    return f"'{name}'" if any(c in name for c in " .-%()") else name


for t in TABLAS:
    df = pd.read_csv(DATA / f"{t}.csv")
    cols, types = [], []
    for c in df.columns:
        dt, mt = tipo(df[c], c)
        lines = [f"\tcolumn {q(c)}", f"\t\tdataType: {dt}"]
        if dt in ("int64", "double"):
            lines.append(f"\t\tformatString: {FORMATOS.get(c, '0' if dt == 'int64' else '#,0.00')}")
            lines.append("\t\tsummarizeBy: none" if c.endswith("_id") or c in ("anio", "mes", "grado", "orden", "lista_pct", "mes_pronosticado", "anio_lectivo", "orden_semaforo", "dia_semana") else "\t\tsummarizeBy: sum")
        elif dt == "dateTime":
            lines.append("\t\tformatString: dd/mm/yyyy")
            lines.append("\t\tsummarizeBy: none")
        else:
            lines.append("\t\tsummarizeBy: none")
        if c in OCULTAS:
            lines.append("\t\tisHidden")
        if t == "fact_riesgo_octubre" and c == "semaforo":
            lines.append("\t\tsortByColumn: orden_semaforo")
        if t == "dim_fecha" and c == "mes_nombre":
            lines.append("\t\tsortByColumn: mes")
        if t == "fact_alumno_mes" and c == "mes_nombre":
            lines.append("\t\tsortByColumn: mes")
        if t == "metricas_modelos" and c == "Modelo":
            lines.append("\t\tsortByColumn: orden")
        lines.append(f"\t\tsourceColumn: {c}")
        lines.append(f"\t\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_URL, t + '.' + c)}")
        cols.append("\n".join(lines))
        types.append(f'{{"{c}", {mt}}}')
    m = (f'\t\t\t\tlet\n'
         f'\t\t\t\t    Origen = Csv.Document(File.Contents(CarpetaDatos & "{t}.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),\n'
         f'\t\t\t\t    Encabezados = Table.PromoteHeaders(Origen, [PromoteAllScalars = true]),\n'
         f'\t\t\t\t    Tipos = Table.TransformColumnTypes(Encabezados, {{{", ".join(types)}}}, "en-US")\n'
         f'\t\t\t\tin\n'
         f'\t\t\t\t    Tipos')
    body = f"table {t}\n\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_URL, t)}\n\n" + "\n\n".join(cols) + \
           f"\n\n\tpartition {t} = m\n\t\tmode: import\n\t\tsource =\n{m}\n\n\tannotation PBI_ResultType = Table\n"
    (DEF / "tables" / f"{t}.tmdl").write_text(body, encoding="utf-8")

MEDIDAS = [
    ("Alumnos", "DISTINCTCOUNT(dim_alumno[alumno_id])", "#,0"),
    ("Registros de asistencia", "COUNTROWS(fact_asistencia)", "#,0"),
    ("% Ausencia", "DIVIDE(SUM(fact_asistencia[ausente]), COUNTROWS(fact_asistencia))", "0.0%"),
    ("% Tardanza", "DIVIDE(SUM(fact_asistencia[tarde]), COUNTROWS(fact_asistencia))", "0.0%"),
    ("% Meses crónicos", "AVERAGE(fact_alumno_mes[cronico_mes])", "0.0%"),
    ("% Crónico mes siguiente (real)", "AVERAGE(fact_alumno_mes[cronico_mes_siguiente])", "0.0%"),
    ("Riesgo medio pronosticado", "AVERAGE(fact_alumno_mes[probabilidad])", "0.0%"),
    ("Lluvia total (mm)", "SUM(dim_fecha[lluvia_mm])", "#,0"),
    ("Alumnos evaluados (oct)", "COUNTROWS(fact_riesgo_octubre)", "#,0"),
    ("Alumnos en rojo", 'CALCULATE(COUNTROWS(fact_riesgo_octubre), fact_riesgo_octubre[semaforo] = "Rojo")', "#,0"),
    ("Alumnos en amarillo", 'CALCULATE(COUNTROWS(fact_riesgo_octubre), fact_riesgo_octubre[semaforo] = "Amarillo")', "#,0"),
    ("Acierto de la alerta", 'DIVIDE(CALCULATE(COUNTROWS(fact_riesgo_octubre), fact_riesgo_octubre[resultado_real] = "Crónico"), COUNTROWS(fact_riesgo_octubre))', "0.0%"),
    ("Riesgo medio (oct)", "AVERAGE(fact_riesgo_octubre[probabilidad])", "0.0%"),
    ("Recall modelo", 'CALCULATE(MAX(metricas_modelos[Recall]), metricas_modelos[Modelo] = "Regresión Logística")', "0.0%"),
    ("Recall regla actual", 'CALCULATE(MAX(metricas_modelos[Recall]), metricas_modelos[orden] = 1)', "0.0%"),
    ("PR-AUC modelo", 'CALCULATE(MAX(metricas_modelos[PR_AUC]), metricas_modelos[Modelo] = "Regresión Logística")', "0.000"),
    ("ROC-AUC modelo", 'CALCULATE(MAX(metricas_modelos[ROC_AUC]), metricas_modelos[Modelo] = "Regresión Logística")', "0.000"),
]
med = "table Medidas\n\tlineageTag: " + str(uuid.uuid5(uuid.NAMESPACE_URL, "Medidas")) + "\n\n"
for n, e, f in MEDIDAS:
    med += f"\tmeasure '{n}' = {e}\n\t\tformatString: {f}\n\t\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_URL, 'm.' + n)}\n\n"
med += ("\tcolumn Columna\n\t\tdataType: string\n\t\tisHidden\n\t\tsummarizeBy: none\n\t\tsourceColumn: Columna\n"
        f"\t\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_URL, 'Medidas.Columna')}\n\n"
        "\tpartition Medidas = m\n\t\tmode: import\n\t\tsource =\n"
        '\t\t\t\tlet\n\t\t\t\t    Origen = #table(type table [Columna = text], {})\n\t\t\t\tin\n\t\t\t\t    Origen\n\n'
        "\tannotation PBI_ResultType = Table\n")
(DEF / "tables" / "Medidas.tmdl").write_text(med, encoding="utf-8")

REL = [("fact_asistencia", "alumno_id", "dim_alumno", "alumno_id"),
       ("fact_asistencia", "fecha", "dim_fecha", "fecha"),
       ("dim_alumno", "centro_id", "dim_centro", "centro_id"),
       ("fact_alumno_mes", "alumno_id", "dim_alumno", "alumno_id"),
       ("fact_riesgo_octubre", "alumno_id", "dim_alumno", "alumno_id")]
rel = ""
for a, ca, b, cb in REL:
    rel += f"relationship {uuid.uuid5(uuid.NAMESPACE_URL, a + ca + b)}\n\tfromColumn: {a}.{ca}\n\ttoColumn: {b}.{cb}\n\n"
(DEF / "relationships.tmdl").write_text(rel, encoding="utf-8")

carpeta = CARPETA.replace("\\\\", "\\")
(DEF / "expressions.tmdl").write_text(
    f'expression CarpetaDatos = "{carpeta}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n'
    f"\tlineageTag: {uuid.uuid5(uuid.NAMESPACE_URL, 'CarpetaDatos')}\n\n"
    "\tannotation PBI_ResultType = Text\n", encoding="utf-8")
(DEF / "model.tmdl").write_text(
    "model Model\n\tculture: es-ES\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: es-ES\n"
    "\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
    + "".join(f"ref table {t}\n" for t in TABLAS + ["Medidas"]) + "\nref cultureInfo es-ES\n", encoding="utf-8")
(DEF / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1600\n", encoding="utf-8")
(DEF / "cultures").mkdir(exist_ok=True)
(DEF / "cultures" / "es-ES.tmdl").write_text("cultureInfo es-ES\n", encoding="utf-8")
(SM / "definition.pbism").write_text('{\n  "version": "4.2",\n  "settings": {}\n}\n', encoding="utf-8")
print("TMDL listo en", SM)
