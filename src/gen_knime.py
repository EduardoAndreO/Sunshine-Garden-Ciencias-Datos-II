"""Genera el workflow KNIME del proyecto (réplica sin código del modelo de Python).

Uso: python gen_knime.py <carpeta_salida> <ruta_sqlite_en_la_pc>
Crea <carpeta_salida>/SunshineGarden_CD2/ (workflow KNIME 5.x).
"""
import os, sys, shutil
from xml.sax.saxutils import escape

OUT = os.path.join(sys.argv[1], "SunshineGarden_CD2")
DB = sys.argv[2]

HDR = ('<?xml version="1.0" encoding="UTF-8"?>\n<config xmlns="http://www.knime.org/2008/09/XMLConfig" '
       'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:schemaLocation="http://www.knime.org/2008/09/XMLConfig '
       'http://www.knime.org/XMLConfig_2008_09.xsd" key="{key}">\n')

def a(s):
    return escape(str(s), {'"': "&quot;"}).replace("\n", "%%00010")

def e(k, t, v):
    if v is None:
        return f'<entry key="{a(k)}" type="{t}" isnull="true" value=""/>'
    if t == "xboolean":
        v = "true" if v else "false"
    return f'<entry key="{a(k)}" type="{t}" value="{a(v)}"/>'

def s(k, v): return e(k, "xstring", v)
def b(k, v): return e(k, "xboolean", v)
def i(k, v): return e(k, "xint", v)
def d(k, v): return e(k, "xdouble", v)
def c(k, *items): return f'<config key="{a(k)}">' + "".join(items) + "</config>"
def arr(k, vals): return c(k, i("array-size", len(vals)), *[s(str(n), v) for n, v in enumerate(vals)])

BASE = dict(bn="KNIME Base Nodes", bs="org.knime.base", bv="5.12.0.v202606261225",
            fn="KNIME Base nodes", fs="org.knime.features.base.feature.group", fv="5.12.0.v202606261225")
JS = dict(bn="KNIME Java Snippet Nodes", bs="org.knime.jsnippets", bv="5.12.0.v202606171353",
          fn="KNIME Javasnippet", fs="org.knime.features.javasnippet.feature.group", fv="5.12.0.v202606171353")
DBB = dict(bn="KNIME database extensions", bs="org.knime.database.extensions", bv="5.12.0.v202603171725",
           fn="KNIME Database", fs="org.knime.features.database.feature.group", fv="5.12.0.v202603171725")
DBN = dict(bn="KNIME database nodes", bs="org.knime.database.nodes", bv="5.12.0.v202603171725",
           fn="KNIME Database", fs="org.knime.features.database.feature.group", fv="5.12.0.v202603171725")

def node_settings(factory, name, bundle, model, nout, label, extra=""):
    ports = "".join(c(f"port_{p}", i("index", p), s("port_dir_location", None)) for p in range(1, nout + 1))
    ann = c("nodeAnnotation", s("text", label), s("contentType", "text/plain"), i("bgcolor", 16777215),
            i("x-coordinate", 0), i("y-coordinate", 0), i("width", 0), i("height", 0), s("alignment", "CENTER"),
            i("borderSize", 0), i("borderColor", 0), i("defFontSize", -1), i("annotation-version", 20230412), c("styles"))
    body = (s("node_file", "settings.xml") + c("flow_stack") +
            c("internal_node_subsettings", s("memory_policy", "CacheSmallInMemory")) +
            c("model", model) + extra + ann + s("customDescription", None) + s("state", "CONFIGURED") +
            s("factory", factory) + s("node-name", name) + s("node-bundle-name", bundle["bn"]) +
            s("node-bundle-symbolic-name", bundle["bs"]) + s("node-bundle-vendor", "KNIME AG, Zurich, Switzerland") +
            s("node-bundle-version", bundle["bv"]) + s("node-feature-name", bundle["fn"]) +
            s("node-feature-symbolic-name", bundle["fs"]) + s("node-feature-vendor", "KNIME AG, Zurich, Switzerland") +
            s("node-feature-version", bundle["fv"]) + c("factory_settings") + s("name", name) +
            b("hasContent", False) + b("isInactive", False) + c("ports", ports) +
            c("filestores", s("file_store_location", None), s("file_store_id", None)))
    return HDR.format(key="settings.xml") + body + "\n</config>\n"

def colfilter(key, incl, excl, enforce="EnforceInclusion"):
    return c(key, s("filter-type", "STANDARD"), arr("included_names", incl), arr("excluded_names", excl),
             s("enforce_option", enforce),
             c("name_pattern", s("pattern", ""), s("type", "Wildcard"), b("caseSensitive", True), b("excludeMatching", False)),
             c("datatype", c("typelist")))

def rules_model(rules, newcol, append=True, replace=""):
    return (c("rules", i("array-size", len(rules)), *[s(str(n), r) for n, r in enumerate(rules)]) +
            s("new-column-name", newcol) + s("replace-column-name", replace) + b("append-column", append) +
            b("disallowLongOutputForCompatibility", False))

def rowfilter_model(rule, include):
    return (c("rules", i("array-size", 1), s("0", rule)) + s("new-column-name", "") + s("replace-column-name", "") +
            b("append-column", True) + b("disallowLongOutputForCompatibility", False) +
            c("include_Internals", s("SettingsModelID", "SMID_boolean"), b("EnabledStatus", True)) + b("include", include))

def query_model(sql):
    return (s("sql_statement", sql) +
            c("external_to_knime_mapping_Internals", s("SettingsModelID", "SMID_dataTypeMapping"), b("EnabledStatus", True)) +
            c("external_to_knime_mapping"))

def scorer_model(first, second):
    return (s("first", first) + s("second", second) + s("flowVarPrefix", None) + b("sortingReversed", False) +
            i("sortingStrategy", 0) + b("ignore.missing.values", True))

NUM = ["dias", "ausencias", "tardanzas", "aus_injustificadas", "aus_lunes_viernes", "racha_max_aus", "lluvia_mm_mes",
       "dias_lluvia_fuerte", "tasa_ausencia", "tasa_tardanza", "tasa_ausencia_mes_ant", "sin_mes_anterior",
       "tasa_ausencia_acum", "meses_cronico_previos", "grado", "edad_meses", "num_hermanos", "distancia_km",
       "tiene_telefono", "usa_portal"]
CAT = ["centro_id", "zona", "jornada", "sexo", "parentesco", "nivel_educativo", "ocupacion", "medio_transporte"]
EXCL = ["alumno_id", "anio", "mes", "cronico_mes", "cronico_mes_siguiente", "objetivo"]

SQL_DATOS = """-- Dataset alumno-mes del almacén (mart_dataset_modelo), mismo que usa el notebook de Python
-- Escala: lluvia en cientos de mm y edad en años (ayuda a que converja el solver SAG)
-- Imputación: mes anterior faltante (primer mes del año) = mediana de entrenamiento 0.0476 + indicador
SELECT alumno_id, anio, mes, dias, ausencias, tardanzas, aus_injustificadas, aus_lunes_viernes, racha_max_aus,
       lluvia_mm_mes / 100.0 AS lluvia_mm_mes, dias_lluvia_fuerte, tasa_ausencia, tasa_tardanza, cronico_mes,
       COALESCE(tasa_ausencia_mes_ant, 0.0476190476) AS tasa_ausencia_mes_ant,
       CASE WHEN tasa_ausencia_mes_ant IS NULL THEN 1 ELSE 0 END AS sin_mes_anterior,
       tasa_ausencia_acum, meses_cronico_previos, cronico_mes_siguiente,
       centro_id, zona, jornada, grado, sexo, edad_meses / 12.0 AS edad_meses, parentesco, nivel_educativo, ocupacion,
       num_hermanos, distancia_km, medio_transporte, tiene_telefono, usa_portal
FROM mart_dataset_modelo
WHERE cronico_mes_siguiente IS NOT NULL"""

SQL_PERFIL = """-- Perfil anual por alumno calculado directo del modelo estrella (fact_asistencia + dim_fecha)
SELECT f.alumno_id,
       AVG(CASE WHEN f.estado = 'A' THEN 1.0 ELSE 0 END) AS tasa_ausencia,
       AVG(CASE WHEN f.estado = 'T' THEN 1.0 ELSE 0 END) AS tasa_tardanza,
       1.0 * SUM(CASE WHEN f.estado = 'A' AND d.dia_semana IN (0, 4) THEN 1 ELSE 0 END)
           / MAX(SUM(CASE WHEN f.estado = 'A' THEN 1 ELSE 0 END), 1) AS prop_lunes_viernes,
       1.0 * SUM(CASE WHEN f.estado = 'A' AND f.justificada = 0 THEN 1 ELSE 0 END)
           / MAX(SUM(CASE WHEN f.estado = 'A' THEN 1 ELSE 0 END), 1) AS prop_injustificadas
FROM fact_asistencia f
JOIN dim_fecha d ON d.fecha = f.fecha
WHERE d.anio = 2025
GROUP BY f.alumno_id"""

nodes = []  # (id, folder, xml, x, y)
def add(nid, title, xml, x, y):
    nodes.append((nid, f"{title} (#{nid})", xml, x, y))

# 1 SQLite Connector: se toma la plantilla y se cambia la ruta
tpl = open(os.path.join(os.path.dirname(__file__), "knime_tpl_sqlite.xml"), encoding="utf-8").read()
tpl = tpl.replace("knime://knime.workflow/../../TheData/Misc/WebActivity.sqlite", escape(DB))
tpl = tpl.replace('key="useLatestDriver" type="xboolean" value="false"', 'key="useLatestDriver" type="xboolean" value="true"')
tpl = tpl.replace('value="Connect to SQL database"', 'value="Almacén estrella SQLite"')
add(1, "SQLite Connector", tpl, 80, 220)
add(2, "DB Query Reader", node_settings("org.knime.database.node.io.reader.query.DBQueryReaderNodeFactory", "DB Query Reader", DBN,
                                         query_model(SQL_DATOS), 1, "Dataset alumno-mes"), 240, 140)
add(3, "Rule Engine", node_settings("org.knime.base.node.rules.engine.RuleEngineNodeFactory", "Rule Engine", JS,
                                    rules_model(['$cronico_mes_siguiente$ = 1 => "Si"', 'TRUE => "No"'], "objetivo"), 1,
                                    "Objetivo Si/No"), 400, 140)
add(4, "Rule-based Row Filter", node_settings("org.knime.base.node.rules.engine.RuleEngineFilterNodeFactory", "Rule-based Row Filter", JS,
                                              rowfilter_model("$anio$ <= 2025 => TRUE", True), 1, "Entrenamiento 2024-2025"), 560, 80)
add(5, "Rule-based Row Filter", node_settings("org.knime.base.node.rules.engine.RuleEngineFilterNodeFactory", "Rule-based Row Filter", JS,
                                              rowfilter_model("$anio$ <= 2025 => TRUE", False), 1, "Prueba 2026"), 560, 220)
lr_model = (s("target", "objetivo") + colfilter("column-filter", NUM + CAT, EXCL) +
            c("targetReferenceCategory", s("datacell", "org.knime.core.data.def.StringCell"),
              c("org.knime.core.data.def.StringCell", s("StringCell", "No"))) +
            b("useOrderFromTargetDomain", False) + b("useOrderFromFeatureDomain", False) + s("solver", "SAG") +
            i("maxEpoch", 5000) + b("performLazy", False) + d("epsilon", 1e-4) + s("learningRateStrategy", "LineSearch") +
            s("prior", "Gauss") + d("stepSize", 0.1) + d("priorVariance", 20.0) + b("inMemory", True) + s("seed", "2026") +
            i("chunkSize", 10000) + b("calcCoefficientStatistics", True))
add(6, "Logistic Regression Learner", node_settings(
    "org.knime.base.node.mine.regression.logistic.learner4.LogRegLearnerNodeFactory4", "Logistic Regression Learner", BASE,
    lr_model, 3, "Regresión Logística (L2)"), 740, 80)
add(7, "Logistic Regression Predictor", node_settings(
    "org.knime.base.node.mine.regression.logistic.predictor.LogisticRegressionPredictorNodeFactory", "Logistic Regression Predictor", BASE,
    b("has_custom_predicition_name", False) + s("custom_prediction_name", "Prediction (objetivo)") +
    b("include_probabilites", True) + s("propability_columns_suffix", ""), 1, "Probabilidad 2026"), 900, 220)
add(8, "Rule Engine", node_settings("org.knime.base.node.rules.engine.RuleEngineNodeFactory", "Rule Engine", JS,
                                    rules_model(['$P (objetivo=Si)$ >= 0.39 => "Si"', 'TRUE => "No"'], "alerta_umbral_039"), 1,
                                    "Umbral amarillo 0.39"), 1060, 220)
add(9, "Rule Engine", node_settings("org.knime.base.node.rules.engine.RuleEngineNodeFactory", "Rule Engine", JS,
                                    rules_model(['$cronico_mes$ = 1 => "Si"', 'TRUE => "No"'], "regla_actual"), 1,
                                    "Regla actual (crónico este mes)"), 1220, 220)
SC = "org.knime.base.node.mine.scorer.accuracy.AccuracyScorer2NodeFactory"
add(10, "Scorer", node_settings(SC, "Scorer", BASE, scorer_model("objetivo", "Prediction (objetivo)"), 2, "Modelo, corte 0.5"), 1380, 100)
add(11, "Scorer", node_settings(SC, "Scorer", BASE, scorer_model("objetivo", "alerta_umbral_039"), 2, "Modelo, umbral 0.39"), 1380, 220)
add(12, "Scorer", node_settings(SC, "Scorer", BASE, scorer_model("objetivo", "regla_actual"), 2, "Regla actual"), 1380, 340)
# Rama de segmentación
add(13, "DB Query Reader", node_settings("org.knime.database.node.io.reader.query.DBQueryReaderNodeFactory", "DB Query Reader", DBN,
                                          query_model(SQL_PERFIL), 1, "Perfil por alumno 2025"), 240, 420)
PERF = ["tasa_ausencia", "tasa_tardanza", "prop_lunes_viernes", "prop_injustificadas"]
add(14, "Normalizer", node_settings("org.knime.base.node.preproc.normalize3.Normalizer3NodeFactory", "Normalizer", BASE,
                                     s("mode", "Z_SCORE") + d("new-min", 0.0) + d("new-max", 1.0) +
                                     colfilter("data-column-filter", PERF, ["alumno_id"]), 2, "Z-score"), 400, 420)
km = (c("columnFilter", s("mode", "MANUAL"),
        c("patternFilter", s("pattern", ""), b("isCaseSensitive", False), b("isInverted", False)),
        c("manualFilter", arr("manuallySelected", PERF), arr("manuallyDeselected", ["alumno_id"]), b("includeUnknownColumns", False)),
        c("typeFilter", c("selectedTypes", i("array-size", 0)))) +
      i("nrOfClusters", 3) + s("centroidInitialization", "RANDOM_INITIALIZATION") + b("useStaticRandomSeed", True) +
      s("seedValue", "2026") + i("maxIterations", 99) + b("enableHilite", False))
add(15, "k-Means", node_settings("org.knime.base.node.mine.cluster.kmeans.KMeansNodeFactory", "k-Means", BASE, km, 2,
                                  "K-Means k=3"), 560, 420)

CSVW = open(os.path.join(os.path.dirname(__file__), "knime_tpl_csvwriter.xml"), encoding="utf-8").read()
OLDP = "RUTA_SALIDA.csv"
RES = DB.rsplit("\\data\\", 1)[0] + "\\knime\\resultados"
def csvw(fname, label):
    x = CSVW.replace(escape(OLDP), escape(RES + "\\" + fname))
    x = x.replace('key="create_missing_folders" type="xboolean" value="false"', 'key="create_missing_folders" type="xboolean" value="true"')
    x = x.replace('key="state" type="xstring" value="EXECUTED"', 'key="state" type="xstring" value="CONFIGURED"')
    x = x.replace('key="hasContent" type="xboolean" value="true"', 'key="hasContent" type="xboolean" value="false"')
    x = x.replace('key="file_store_id" type="xstring" value="bfb0556e-0536-442b-ac05-d0f4e1d24d96"', 'key="file_store_id" type="xstring" isnull="true" value=""')
    import re
    x = re.sub(r'(<config key="nodeAnnotation">\s*<entry key="text" type="xstring" value=")[^"]*"', lambda m: m.group(1) + escape(label) + '"', x)
    assert RES.split("\\")[-1] in x
    return x
add(16, "CSV Writer", csvw("scorer_modelo_050.csv", "Métricas corte 0.5"), 1540, 100)
add(17, "CSV Writer", csvw("scorer_modelo_039.csv", "Métricas umbral 0.39"), 1540, 220)
add(18, "CSV Writer", csvw("scorer_regla_actual.csv", "Métricas regla actual"), 1540, 340)
add(19, "CSV Writer", csvw("coeficientes_logistica.csv", "Coeficientes"), 900, 60)
add(20, "CSV Writer", csvw("kmeans_alumnos.csv", "Segmento por alumno"), 740, 420)

conns = [(10, 2, 16, 1), (11, 2, 17, 1), (12, 2, 18, 1), (6, 2, 19, 1), (15, 1, 20, 1), (1, 1, 2, 1), (2, 1, 3, 1), (3, 1, 4, 1), (3, 1, 5, 1), (4, 1, 6, 1), (6, 1, 7, 1), (5, 1, 7, 2),
         (7, 1, 8, 1), (8, 1, 9, 1), (9, 1, 10, 1), (9, 1, 11, 1), (9, 1, 12, 1), (1, 1, 13, 1), (13, 1, 14, 1), (14, 1, 15, 1)]

ANN = [("Alerta temprana de ausentismo crónico · Sunshine Garden (datos sintéticos)\n"
        "Réplica sin código del modelo de Python: lee el almacén estrella en SQLite, entrena una Regresión Logística "
        "con 2024-2025 y la evalúa en 2026 contra la regla actual. Abajo: segmentación K-Means de alumnos (k=3).", 60, 0, 1420, 60)]

if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
for nid, folder, xml, x, y in nodes:
    os.makedirs(os.path.join(OUT, folder))
    with open(os.path.join(OUT, folder, "settings.xml"), "w", encoding="utf-8") as f:
        f.write(xml)

def wf():
    nn = "".join(c(f"node_{nid}", i("id", nid), s("node_settings_file", f"{folder}/settings.xml"), b("node_is_meta", False),
                   s("node_type", "NativeNode"), s("ui_classname", "org.knime.core.node.workflow.NodeUIInformation"),
                   c("ui_settings", c("extrainfo.node.bounds", i("array-size", 4), i("0", x), i("1", y), i("2", 80), i("3", 90))))
                 for nid, folder, xml, x, y in nodes)
    cc = "".join(c(f"connection_{k}", i("sourceID", s1), i("destID", d1), i("sourcePort", sp), i("destPort", dp))
                 for k, (s1, sp, d1, dp) in enumerate(conns))
    an = "".join(c(f"annotation_{k}", s("text", t), s("contentType", "text/plain"), i("bgcolor", 16777215),
                   i("x-coordinate", x), i("y-coordinate", y), i("width", w), i("height", h), s("alignment", "LEFT"),
                   i("borderSize", 10), i("borderColor", 16766976), i("defFontSize", -1), i("annotation-version", 20230412), c("styles"))
                 for k, (t, x, y, w, h) in enumerate(ANN))
    body = (s("created_by", "5.12.0.v202606180846") + b("created_by_nightly", False) + s("version", "5.1.0") + s("name", None) +
            c("authorInformation", s("authored-by", "Eduardo Orellana"), s("authored-when", "2026-12-08 15:10:00 -0600"),
              s("lastEdited-by", None), s("lastEdited-when", None)) +
            s("customDescription", None) + s("state", "IDLE") + c("workflow_credentials") + c("annotations", an) +
            c("nodes", nn) + c("connections", cc) +
            c("workflow_editor_settings", b("workflow.editor.snapToGrid", False), b("workflow.editor.ShowGrid", False),
              i("workflow.editor.gridX", -1), i("workflow.editor.gridY", -1), d("workflow.editor.zoomLevel", 1.0),
              b("workflow.editor.curvedConnections", False), i("workflow.editor.connectionWidth", 1)))
    return HDR.format(key="workflow.knime") + body + "\n</config>\n"

with open(os.path.join(OUT, "workflow.knime"), "w", encoding="utf-8") as f:
    f.write(wf())
with open(os.path.join(OUT, "workflow-metadata.xml"), "w", encoding="utf-8") as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<workflow-metadata content-type="text/plain" '
            'xmlns="http://www.knime.org/core/node/workflow/metadata/v1.0">\n'
            '    <last-modified>2026-12-08T15:10:00.000-06:00</last-modified>\n'
            '    <description>Réplica en KNIME del modelo de alerta temprana de ausentismo crónico (Ciencia de Datos II, CEUTEC). '
            'Datos 100 % sintéticos.</description>\n</workflow-metadata>\n')
print("Workflow generado en", OUT, "con", len(nodes), "nodos y", len(conns), "conexiones")
