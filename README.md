# Sunshine Garden · Alerta temprana de ausentismo crónico

Componente de **Ciencia de Datos** para [Sunshine Garden](https://github.com/EduardoAndreO/Sunshine-Garden_Plataforma-Educativa),
la plataforma web (PWA) de administración de un Centro de Educación Prebásica.
Proyecto final de **Ciencia de Datos II** (CEUTEC, Sec. 773, Ing. Naomy Zoey Rios Reyes) ·
Eduardo André Orellana Mejía (62111505).

> **Datos 100 % sintéticos.** Ningún archivo contiene nombres, DNI ni datos reales de menores.
> Los datos los genera `src/generar_dataset.py` con semilla fija (2026).

## Problema
Al cierre de cada mes, estimar la probabilidad de que cada alumno caiga en **ausentismo crónico**
(faltar al 10 % o más de los días lectivos) el **mes siguiente**, para que la directora llame a tiempo a las familias.

## Resultados principales (prueba en 2026, año no visto)
| Modelo | Recall | Precisión | F1 | ROC‑AUC | PR‑AUC | % alumnos marcados |
|---|---|---|---|---|---|---|
| Regla actual (solo quien ya es crónico) | 51 % | 53 % | 0,521 | 0,619 | 0,456 | 36 % |
| **Regresión Logística (desplegado)** | **80 %** | **51 %** | **0,622** | **0,741** | **0,661** | 59 % |
| Random Forest | 73 % | 51 % | 0,596 | 0,722 | 0,631 | 54 % |
| Gradient Boosting | 76 % | 51 % | 0,609 | 0,727 | 0,647 | 56 % |

- Con una lista del **mismo tamaño** que la regla actual, el modelo acierta 321 casos frente a 293 y detecta
  **95 de 281 alumnos que aún no eran crónicos** (la regla actual no puede ver ninguno).
- Semáforo: **rojo** (prob ≥ 0,64) acierta 67 % y alcanza al 45 % de los casos marcando al 25 % de los alumnos;
  **amarillo** (≥ 0,39, máximo F1 en 2025) alcanza al 80 %.
- K‑Means (k = 3) separa tres perfiles: asistencia regular (336), ausentismo moderado que sube en temporada (178)
  y ausentismo persistente (38).

## Estructura
```
SunshineGarden_CD2_Final.ipynb   Notebook completo: ETL → limpieza → carga SQLite → EDA → modelos → exportación
src/generar_dataset.py           Generador del dataset sintético (semilla 2026)
src/alerta.py                    Reglas de semáforo, motivos y acción recomendada
src/puntuar_mes.py               Proceso batch mensual: puntúa un mes y genera SQL de carga para Supabase
src/construir_dashboard.py       Inserta los datos en el dashboard (HTML único)
data/raw/                        6 tablas crudas con errores de captura inyectados
data/processed/                  Dataset alumno‑mes, bitácora de limpieza, métricas, segmentos, riesgo
data/sunshine_dw.sqlite          Almacén analítico en estrella (+ fact_riesgo_mensual)
models/modelo_riesgo.joblib      Pipeline final (preprocesamiento + modelo + umbrales)
figs/                            13 figuras (EDA y modelos)
dashboard/index.html             Dashboard / demo (abrir con doble clic, no necesita servidor)
integracion/                     Migración idempotente de la tabla riesgo_ausentismo (Supabase) y SQL de carga
docs/                            Documento final (PDF y DOCX) y guion de la presentación
powerbi/                         Proyecto Power BI (PBIP): modelo estrella TMDL, medidas DAX y 3 páginas; datos en powerbi/datos
knime/                           Flujo KNIME 5.12 (.knwf + carpeta) que replica el modelo sin código; ver knime/GUIA_KNIME.md
```

## Cómo reproducir
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/generar_dataset.py data/raw                  # opcional: los CSV ya están versionados
jupyter nbconvert --to notebook --execute --inplace SunshineGarden_CD2_Final.ipynb
python -m src.puntuar_mes --anio 2026 --mes 10 --sql integracion/carga_riesgo_2026_11.sql
```
Probado con Python 3.13, pandas 3.0, scikit‑learn 1.9 (≈ 1–2 min en un portátil).

## Tablero en Power BI

`powerbi/` es un proyecto de Power BI (formato PBIP: modelo semántico en TMDL + informe en PBIR), generado desde código con `src/exportar_powerbi.py`, `src/gen_pbip.py` y `src/gen_report.py`.

- **Modelo estrella:** `fact_asistencia` → `dim_alumno` → `dim_centro`, `fact_asistencia` → `dim_fecha`; además `fact_alumno_mes` y `fact_riesgo_octubre` (salida del modelo) ligadas a `dim_alumno`. 17 medidas DAX en la tabla `Medidas`.
- **Páginas:** 1) Resumen y exploración, 2) Modelo (métricas, curva de ganancia, importancia, segmentos K-Means), 3) Lista de la directora (semáforo de octubre 2026 y resultado real de noviembre).
- **Abrir:** doble clic en `powerbi/SunshineGarden_CD2.pbip`. Si la carpeta no es `C:\Sunshine_Garden_CD2`, cambie el parámetro `CarpetaDatos` (Transformar datos → Administrar parámetros) y pulse **Actualizar**.
- `powerbi/scripts/_verificar.ps1` consulta el modelo abierto (vía el puerto local de Analysis Services) y comprueba que las medidas coinciden con el notebook.

## Conexión con Sunshine Garden
1. Al cierre de mes, `src/puntuar_mes.py` lee la tabla alumno‑mes (hoy CSV; en producción, consulta a Supabase).
2. Escribe el riesgo en la tabla `riesgo_ausentismo` (`integracion/0001_riesgo_ausentismo.sql`, con RLS: solo personal del centro).
3. El panel de la directora muestra el semáforo, los motivos y la acción recomendada (ver `dashboard/index.html`).

## Limitaciones
Los datos son simulados: los efectos (lluvia, distancia, portal) son supuestos del generador y deben confirmarse
con datos reales. El modelo distingue bien pero no es perfecto (ROC‑AUC 0,74), y sus probabilidades están
sobreestimadas por los pesos balanceados: se usan como puntaje para ordenar, no como probabilidad exacta.
