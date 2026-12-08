# Flujo KNIME · Alerta temprana de ausentismo (réplica sin código)

`SunshineGarden_CD2.knwf` es un flujo de KNIME 5.12 que repite, sin código, el modelo del notebook de Python. Se genera con `src/gen_knime.py` y puede abrirse y ejecutarse en cualquier KNIME 5.x.

## Cómo abrirlo
1. En KNIME vaya a **Menu → Import workflow**.
2. Elija `knime/SunshineGarden_CD2.knwf`.
3. Pulse **Execute all**.
4. Si la carpeta del proyecto no es `C:\Sunshine_Garden_CD2`, cambie la ruta en dos lugares: en el nodo *SQLite Connector* y en los *CSV Writer*.

## Qué hace (20 nodos)
| Paso | Nodo(s) | Detalle |
|---|---|---|
| 1 | SQLite Connector | Abre el almacén estrella `data/sunshine_dw.sqlite` |
| 2 | DB Query Reader | Lee `mart_dataset_modelo` (4,799 alumno-mes, el mismo dataset del notebook). Imputa el mes anterior faltante con la mediana de entrenamiento y agrega un indicador. Escala la lluvia y la edad |
| 3 | Rule Engine | Crea `objetivo` = "Si" si el alumno es crónico el mes siguiente |
| 4 | Rule-based Row Filter ×2 | Entrenamiento 2024-2025 / prueba 2026, la misma validación temporal que en Python |
| 5 | Logistic Regression Learner | Solver SAG con prior Gauss (regularización L2). Variables: 20 numéricas y 8 categóricas |
| 6 | Logistic Regression Predictor | Calcula la probabilidad `P (objetivo=Si)` para 2026 |
| 7 | Rule Engine ×2 | Alerta con umbral 0.39 (amarillo) y la "regla actual" (crónico este mes) |
| 8 | Scorer ×3 | Matriz de confusión y métricas: modelo con corte 0.5, modelo con umbral 0.39 y regla actual |
| 9 | CSV Writer ×5 | Guarda las métricas, los coeficientes y los segmentos en `knime/resultados/` |
| 10 | DB Query Reader → Normalizer → k-Means | Calcula en SQL el perfil 2025 de cada alumno (`fact_asistencia` + `dim_fecha`), lo normaliza con Z-score y lo agrupa con K-Means, k = 3 |

## Diferencias con Python
- En Python se usó `class_weight="balanced"`; KNIME no pondera clases. Por eso, con corte 0.5, KNIME marca a menos alumnos y el recall baja. Con el umbral 0.39 se acerca al de Python.
- KNIME regulariza con un prior Gauss (varianza 20) y Python con C = 0.05. Los dos son L2, pero con distinta fuerza.
- El perfil de K-Means en KNIME usa 4 variables calculadas en SQL. En Python se usaron 7, así que los grupos pueden no coincidir uno a uno.
