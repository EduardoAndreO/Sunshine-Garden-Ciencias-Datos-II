"""Genera el informe PBIR (carpeta .Report) y el archivo .pbip para Power BI Desktop."""
import json, os, sys, uuid, shutil

BASE = sys.argv[1]  # carpeta powerbi/
NOMBRE = "SunshineGarden_CD2"
REP = os.path.join(BASE, f"{NOMBRE}.Report")
DEF = os.path.join(REP, "definition")
SCH = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
THEME = "CY24SU10"

def w(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)

def uid(s):
    return uuid.uuid5(uuid.NAMESPACE_URL, "sg-cd2/" + s).hex[:20]

def lit(v):
    return {"expr": {"Literal": {"Value": v}}}

def col(t, c):
    return {"field": {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}},
            "queryRef": f"{t}.{c}", "nativeQueryRef": c}

def mea(m, t="Medidas"):
    return {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": t}}, "Property": m}},
            "queryRef": f"{t}.{m}", "nativeQueryRef": m}

def agg(t, c, f=0, alias=None):  # f: 0=Sum 1=Avg 3=Min 4=Max
    return {"field": {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}, "Function": f}},
            "queryRef": f"{['Sum','Avg','','Min','Max'][f]}({t}.{c})", "nativeQueryRef": alias or c}

def visual(page, name, vtype, x, y, wd, h, roles=None, title=None, objects=None):
    v = {"visualType": vtype, "drillFilterOtherVisuals": True}
    if roles:
        v["query"] = {"queryState": {r: {"projections": p} for r, p in roles.items()}}
    if vtype == "card" and not objects:
        objects = {"categoryLabels": [{"properties": {"show": lit("false")}}]}
    if objects:
        v["objects"] = objects
    vc = {"$schema": f"{SCH}/visualContainer/1.0.0/schema.json", "name": uid(page + name),
          "position": {"x": x, "y": y, "z": 0, "width": wd, "height": h, "tabOrder": 0}, "visual": v}
    if title:
        v["visualContainerObjects"] = {"title": [{"properties": {"show": lit("true"), "text": lit("'" + title.replace("'", "''") + "'")}}]}
    return vc

def texto(page, name, txt, x, y, wd, h, size="18pt", sub=None):
    runs = [{"value": txt, "textStyle": {"fontWeight": "bold", "fontSize": size}}]
    paras = [{"textRuns": runs}]
    if sub:
        paras.append({"textRuns": [{"value": sub, "textStyle": {"fontSize": "11pt"}}]})
    return visual(page, name, "textbox", x, y, wd, h, objects={"general": [{"properties": {"paragraphs": paras}}]})

def slicer(page, name, t, c, x, y, wd, h, title):
    return visual(page, name, "slicer", x, y, wd, h, {"Values": [col(t, c)]}, title,
                  {"data": [{"properties": {"mode": lit("'Dropdown'")}}],
                   "header": [{"properties": {"show": lit("false")}}]})

paginas = []

# ---------- Página 1: Resumen y exploración ----------
p = "resumen"
vs = [
    texto(p, "t", "Ausentismo escolar · Sunshine Garden (datos sintéticos 2024-2026)", 20, 0, 1000, 75,
          sub="Exploración del modelo estrella: asistencia diaria por alumno, 8 centros, 3 años lectivos."),
    slicer(p, "s_anio", "dim_fecha", "anio", 1040, 5, 220, 70, "Año"),
    visual(p, "c1", "card", 20, 80, 300, 110, {"Values": [mea("Alumnos")]}, "Alumnos"),
    visual(p, "c2", "card", 335, 80, 300, 110, {"Values": [mea("% Ausencia")]}, "% de ausencia diaria"),
    visual(p, "c3", "card", 650, 80, 300, 110, {"Values": [mea("% Meses crónicos")]}, "% alumno-mes crónicos (≥10 %)"),
    visual(p, "c4", "card", 965, 80, 295, 110, {"Values": [mea("% Tardanza")]}, "% de tardanza"),
    visual(p, "l1", "lineChart", 20, 205, 740, 245,
           {"Category": [col("dim_fecha", "mes_nombre")], "Y": [mea("% Ausencia")], "Series": [col("dim_fecha", "anio")]},
           "% de ausencia por mes y año (picos en temporada de lluvia)"),
    visual(p, "b1", "clusteredBarChart", 775, 205, 485, 245,
           {"Category": [col("dim_alumno", "medio_transporte")], "Y": [mea("% Ausencia")]},
           "% de ausencia por medio de transporte"),
    visual(p, "b2", "clusteredColumnChart", 20, 465, 620, 240,
           {"Category": [col("dim_centro", "nombre")], "Y": [mea("% Ausencia")]},
           "% de ausencia por centro"),
    visual(p, "b3", "clusteredColumnChart", 655, 465, 605, 240,
           {"Category": [col("dim_alumno", "rango_distancia")], "Y": [mea("% Ausencia")]},
           "% de ausencia por distancia a la escuela"),
]
paginas.append(("Resumen y exploración", p, vs))

# ---------- Página 2: Modelo ----------
p = "modelo"
vs = [
    texto(p, "t", "Modelo de alerta temprana: ¿mejora a la regla actual?", 20, 0, 1240, 75,
          sub="Prueba final en 2026 con modelos entrenados en 2024-2025. Desplegado: Regresión Logística (umbral 0.39 amarillo, 0.64 rojo)."),
    visual(p, "c1", "card", 20, 80, 300, 110, {"Values": [mea("Recall modelo")]}, "Recall del modelo (2026)"),
    visual(p, "c2", "card", 335, 80, 300, 110, {"Values": [mea("Recall regla actual")]}, "Recall de la regla actual"),
    visual(p, "c3", "card", 650, 80, 300, 110, {"Values": [mea("PR-AUC modelo")]}, "PR-AUC del modelo"),
    visual(p, "c4", "card", 965, 80, 295, 110, {"Values": [mea("ROC-AUC modelo")]}, "ROC-AUC del modelo"),
    visual(p, "tb", "tableEx", 20, 205, 740, 200,
           {"Values": [col("metricas_modelos", "Modelo"), agg("metricas_modelos", "Recall"), agg("metricas_modelos", "Precision"),
                       agg("metricas_modelos", "F1"), agg("metricas_modelos", "PR_AUC"), agg("metricas_modelos", "ROC_AUC"),
                       agg("metricas_modelos", "Pct_marcados")]},
           "Comparación en el conjunto de prueba 2026"),
    visual(p, "l1", "lineChart", 775, 205, 485, 200,
           {"Category": [col("ganancia_lista", "lista_pct")],
            "Y": [agg("ganancia_lista", "captura_modelo", 0, "Modelo"), agg("ganancia_lista", "captura_azar", 0, "Al azar")]},
           "Curva de ganancia: % de casos captados vs % de la lista"),
    visual(p, "b1", "clusteredBarChart", 20, 420, 620, 285,
           {"Category": [col("importancia_variables", "variable")], "Y": [agg("importancia_variables", "caida_pr_auc")]},
           "Importancia por permutación (caída de PR-AUC)"),
    visual(p, "b2", "clusteredColumnChart", 655, 420, 605, 285,
           {"Category": [col("segmentos", "segmento_nombre")],
            "Y": [agg("segmentos", "tasa_temporada_alta", 0, "Temporada alta"), agg("segmentos", "tasa_temporada_baja", 0, "Temporada baja")]},
           "Segmentos K-Means (k=3): tasa de ausencia por temporada"),
]
paginas.append(("Modelo", p, vs))

# ---------- Página 3: Lista de la directora ----------
p = "lista"
vs = [
    texto(p, "t", "Lista de la directora · alerta de octubre 2026 para noviembre", 20, 0, 800, 75,
          sub="Semáforo del modelo y, como validación, lo que realmente pasó en noviembre."),
    slicer(p, "s_c", "dim_centro", "nombre", 830, 5, 210, 70, "Centro"),
    slicer(p, "s_s", "fact_riesgo_octubre", "semaforo", 1050, 5, 210, 70, "Semáforo"),
    visual(p, "c1", "card", 20, 80, 300, 110, {"Values": [mea("Alumnos evaluados (oct)")]}, "Alumnos evaluados"),
    visual(p, "c2", "card", 335, 80, 300, 110, {"Values": [mea("Alumnos en rojo")]}, "En rojo (llamar esta semana)"),
    visual(p, "c3", "card", 650, 80, 300, 110, {"Values": [mea("Alumnos en amarillo")]}, "En amarillo (seguimiento)"),
    visual(p, "c4", "card", 965, 80, 295, 110, {"Values": [mea("Acierto de la alerta")]}, "% que sí fue crónico en noviembre"),
    visual(p, "tb", "tableEx", 20, 205, 860, 500,
           {"Values": [col("fact_riesgo_octubre", "alumno_id"), col("dim_centro", "nombre"), col("fact_riesgo_octubre", "semaforo"),
                       agg("fact_riesgo_octubre", "probabilidad", 4, "Riesgo"), col("fact_riesgo_octubre", "motivos"),
                       col("fact_riesgo_octubre", "accion_recomendada"), col("fact_riesgo_octubre", "resultado_real")]},
           "Alumnos a contactar (ordene por Riesgo)"),
    visual(p, "d1", "donutChart", 895, 205, 365, 240,
           {"Category": [col("fact_riesgo_octubre", "semaforo")], "Y": [mea("Alumnos evaluados (oct)")]},
           "Alumnos por semáforo"),
    visual(p, "b1", "clusteredBarChart", 895, 460, 365, 245,
           {"Category": [col("dim_centro", "nombre")], "Y": [mea("Riesgo medio (oct)")]},
           "Riesgo medio pronosticado por centro"),
]
paginas.append(("Lista de la directora", p, vs))

# ---------- Escribir ----------
if os.path.exists(REP):
    shutil.rmtree(REP)
w(os.path.join(REP, "definition.pbir"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/1.0.0/schema.json",
    "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NOMBRE}.SemanticModel"}}})
w(os.path.join(DEF, "version.json"), {"$schema": f"{SCH}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
w(os.path.join(DEF, "report.json"), {
    "$schema": f"{SCH}/report/1.0.0/schema.json",
    "themeCollection": {"baseTheme": {"name": THEME, "reportVersionAtImport": "5.59", "type": "SharedResources"}},
    "layoutOptimization": "None",
    "resourcePackages": [{"name": "SharedResources", "type": "SharedResources",
                          "items": [{"name": THEME, "path": f"BaseThemes/{THEME}.json", "type": "BaseTheme"}]}],
    "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True}})
orden = []
for disp, pid, vs in paginas:
    name = uid("page-" + pid)
    orden.append(name)
    pdir = os.path.join(DEF, "pages", name)
    w(os.path.join(pdir, "page.json"), {"$schema": f"{SCH}/page/1.0.0/schema.json", "name": name,
                                         "displayName": disp, "displayOption": "FitToPage", "height": 720, "width": 1280})
    for i, vc in enumerate(vs):
        vc["position"]["z"] = i * 1000
        vc["position"]["tabOrder"] = i * 1000
        w(os.path.join(pdir, "visuals", vc["name"], "visual.json"), vc)
w(os.path.join(DEF, "pages", "pages.json"), {"$schema": f"{SCH}/pagesMetadata/1.0.0/schema.json",
                                              "pageOrder": orden, "activePageName": orden[0]})
w(os.path.join(BASE, f"{NOMBRE}.pbip"), {
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
    "version": "1.0", "artifacts": [{"report": {"path": f"{NOMBRE}.Report"}}], "settings": {"enableAutoRecovery": True}})
with open(os.path.join(BASE, ".gitignore"), "w") as f:
    f.write("**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
print("Informe PBIR listo:", sum(len(v) for _, _, v in paginas), "visuales en", len(paginas), "páginas")
