"""
Generador de datos SINTÉTICOS para el proyecto de Ciencia de Datos II (Sunshine Garden).

No usa ningún dato real de menores. Imita la estructura de las tablas que la plataforma
Sunshine Garden guardará en Supabase (PostgreSQL) y simula 8 Centros de Educación Prebásica
(CEPB) de una dirección distrital durante 3 años lectivos (2024-2026).

Las reglas que generan el ausentismo son supuestos realistas y explícitos (distancia, transporte,
lluvia, edad, día de la semana, etc.). Al final se inyectan errores típicos de captura
(duplicados, formatos mixtos, nulos, valores fuera de rango) para practicar la limpieza.

Uso:  python generar_dataset.py <carpeta_salida>
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SEMILLA = 2026
rng = np.random.default_rng(SEMILLA)
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "data/raw")
OUT.mkdir(parents=True, exist_ok=True)

ANIOS = [2024, 2025, 2026]
N_CENTROS = 8

# ---------------------------------------------------------------- calendario
FERIADOS_MD = ["04-14", "05-01", "09-15", "10-03", "10-04", "10-05", "10-12", "10-21"]
SEMANA_SANTA = {2024: ("03-25", "03-29"), 2025: ("04-14", "04-18"), 2026: ("03-30", "04-03")}


def dias_lectivos(anio):
    d = pd.bdate_range(f"{anio}-02-05", f"{anio}-11-27")
    fer = {pd.Timestamp(f"{anio}-{md}") for md in FERIADOS_MD}
    ss = pd.date_range(f"{anio}-{SEMANA_SANTA[anio][0]}", f"{anio}-{SEMANA_SANTA[anio][1]}")
    return d[~d.isin(fer) & ~d.isin(ss)]


# ---------------------------------------------------------------- clima (lluvia diaria)
clima = []
for anio in ANIOS:
    for f in pd.date_range(f"{anio}-02-01", f"{anio}-11-30"):
        # estación lluviosa del valle de Sula: mayo-octubre, pico sep-oct
        media = {2: 1, 3: 1, 4: 2, 5: 5, 6: 8, 7: 6, 8: 7, 9: 11, 10: 14, 11: 6}[f.month]
        llueve = rng.random() < min(0.15 + media / 20, 0.85)
        mm = round(float(rng.gamma(1.4, media * 1.6)) if llueve else 0.0, 1)
        clima.append((f.date().isoformat(), mm))
clima = pd.DataFrame(clima, columns=["fecha", "lluvia_mm"])
lluvia = dict(zip(pd.to_datetime(clima.fecha), clima.lluvia_mm))

# ---------------------------------------------------------------- centros
centros = pd.DataFrame({
    "centro_id": [f"C{i:02d}" for i in range(1, N_CENTROS + 1)],
    "nombre": [f"CEPB Sintético {i}" for i in range(1, N_CENTROS + 1)],
    "zona": ["Urbana", "Urbana", "Urbana", "Urbana", "Periurbana", "Periurbana", "Rural", "Rural"],
    "jornada": ["Matutina"] * 6 + ["Vespertina"] * 2,
    "docentes": [1, 2, 2, 1, 2, 1, 1, 1],
})
efecto_zona = {"Urbana": 0.0, "Periurbana": 0.25, "Rural": 0.45}

# ---------------------------------------------------------------- alumnos y encargados
alumnos, encargados, movimientos, asistencia = [], [], [], []
aid = 0
for anio in ANIOS:
    for _, c in centros.iterrows():
        n = int(rng.integers(18, 31))
        for _ in range(n):
            aid += 1
            alumno_id = f"A{aid:05d}"
            grado = rng.choice([1, 2, 3], p=[0.25, 0.33, 0.42])
            edad_inicio = {1: 3.5, 2: 4.5, 3: 5.5}[grado] + rng.uniform(-0.4, 0.45)
            nac = pd.Timestamp(f"{anio}-02-05") - pd.Timedelta(days=int(edad_inicio * 365.25))
            sexo = rng.choice(["F", "M"])
            ingreso = pd.Timestamp(f"{anio}-02-05")
            if rng.random() < 0.12:  # ingreso tardío
                ingreso += pd.Timedelta(days=int(rng.integers(20, 150)))
            zona = c.zona
            dist = {"Urbana": rng.gamma(2, 0.6), "Periurbana": rng.gamma(2.2, 1.0), "Rural": rng.gamma(2.5, 1.4)}[zona]
            dist = round(float(min(dist, 15)), 2)
            if dist < 0.8:
                transp = rng.choice(["A pie", "Moto/Taxi"], p=[0.85, 0.15])
            elif dist < 3:
                transp = rng.choice(["A pie", "Bus", "Moto/Taxi", "Vehículo propio"], p=[0.35, 0.35, 0.18, 0.12])
            else:
                transp = rng.choice(["Bus", "Moto/Taxi", "Vehículo propio", "A pie"], p=[0.55, 0.2, 0.15, 0.1])
            parentesco = rng.choice(["Madre", "Padre", "Abuela", "Tía/Tío", "Otro"], p=[0.62, 0.14, 0.15, 0.06, 0.03])
            nivel = rng.choice(["Primaria incompleta", "Primaria completa", "Secundaria", "Universitaria"],
                               p=[0.14, 0.30, 0.41, 0.15])
            ocup = rng.choice(["Hogar", "Empleo formal", "Empleo informal", "Desempleado"], p=[0.30, 0.27, 0.35, 0.08])
            hermanos = int(rng.choice([0, 1, 2, 3, 4], p=[0.22, 0.36, 0.25, 0.12, 0.05]))
            tel = rng.random() < 0.93
            portal = tel and rng.random() < 0.55  # usa el portal de padres de Sunshine Garden
            # -------- riesgo latente (log-odds) con supuestos explícitos
            z = (-3.80 + 0.10 * dist + efecto_zona[zona]
                 + {"A pie": 0.25, "Bus": 0.20, "Moto/Taxi": 0.05, "Vehículo propio": -0.15}[transp]
                 + {1: 0.30, 2: 0.10, 3: 0.0}[grado]
                 + {"Primaria incompleta": 0.35, "Primaria completa": 0.15, "Secundaria": 0.0, "Universitaria": -0.15}[nivel]
                 + {"Hogar": -0.05, "Empleo formal": 0.0, "Empleo informal": 0.20, "Desempleado": 0.30}[ocup]
                 + 0.08 * hermanos - (0.30 if portal else 0.0)
                 + rng.normal(0, 0.45))  # efecto individual no observado
            alumnos.append(dict(alumno_id=alumno_id, centro_id=c.centro_id, anio_lectivo=anio, grado=grado,
                                sexo=sexo, fecha_nacimiento=nac.date().isoformat(),
                                fecha_ingreso=ingreso.date().isoformat(), activo=True))
            encargados.append(dict(encargado_id=f"E{aid:05d}", alumno_id=alumno_id, parentesco=parentesco,
                                   nivel_educativo=nivel, ocupacion=ocup, num_hermanos=hermanos,
                                   distancia_km=dist, medio_transporte=transp, tiene_telefono=tel,
                                   usa_portal=portal))
            movimientos.append(dict(alumno_id=alumno_id, tipo="ingreso", fecha=ingreso.date().isoformat(),
                                    motivo="Matrícula" if ingreso.month == 2 else "Ingreso tardío"))
            # -------- asistencia diaria
            dias = dias_lectivos(anio)
            dias = dias[dias >= ingreso]
            racha = 0.0
            filas = []
            for f in dias:
                mm = lluvia.get(f, 0.0)
                zz = (z + {0: 0.20, 1: 0.0, 2: -0.05, 3: 0.0, 4: 0.25}[f.dayofweek]
                      + (0.35 if f.month in (6, 7) else 0.0)          # temporada de gripe/dengue
                      + (0.012 * mm * (1.6 if transp in ("A pie", "Bus") else 0.7))
                      + racha)
                p = 1 / (1 + np.exp(-zz))
                r = rng.random()
                if r < p:
                    estado = "A"
                    racha = min(racha + 0.5, 1.2)  # las ausencias se encadenan (enfermedad)
                    if mm > 15 and rng.random() < 0.5:
                        motivo = "Lluvia"
                    else:
                        motivo = rng.choice(["Enfermedad", "Familiar", "Transporte", "Sin motivo"],
                                            p=[0.48, 0.18, 0.12, 0.22])
                    just = motivo in ("Enfermedad", "Familiar") and rng.random() < 0.7
                elif r < p + 0.05 + (0.04 if transp == "Bus" else 0):
                    estado, motivo, just, racha = "T", None, False, max(racha - 0.4, 0)
                else:
                    estado, motivo, just, racha = "P", None, False, max(racha - 0.4, 0)
                filas.append((alumno_id, f.date().isoformat(), estado, just, motivo))
            # -------- egreso / traslado (deserción) más probable con alto riesgo
            p_baja = 1 / (1 + np.exp(-(z + 0.6)))
            if rng.random() < p_baja * 0.35 and len(dias) > 40:
                f_baja = dias[int(rng.integers(30, len(dias) - 5))]
                tipo = rng.choice(["egreso", "traslado"], p=[0.6, 0.4])
                movimientos.append(dict(alumno_id=alumno_id, tipo=tipo, fecha=f_baja.date().isoformat(),
                                        motivo=rng.choice(["Cambio de domicilio", "Migración", "Económico", "Otro"])))
                alumnos[-1]["activo"] = False
                filas = [a for a in filas if a[1] <= f_baja.date().isoformat()]
            asistencia.extend(filas)

alumnos = pd.DataFrame(alumnos)
encargados = pd.DataFrame(encargados)
movimientos = pd.DataFrame(movimientos)
asistencia = pd.DataFrame(asistencia, columns=["alumno_id", "fecha", "estado", "justificada", "motivo"])
asistencia.insert(0, "asistencia_id", range(1, len(asistencia) + 1))

# ---------------------------------------------------------------- inyección de errores de captura
def muestra(df, frac):
    return df.sample(frac=frac, random_state=int(rng.integers(1e9))).index

# alumnos: sexo y grado con formatos mixtos, nacimientos nulos o imposibles, duplicados
i = muestra(alumnos, 0.08); alumnos.loc[i, "sexo"] = alumnos.loc[i, "sexo"].map({"F": "Femenino", "M": "masculino"})
i = muestra(alumnos, 0.05); alumnos.loc[i, "sexo"] = alumnos.loc[i, "sexo"].str.lower()
alumnos["grado"] = alumnos["grado"].astype(object)
i = muestra(alumnos, 0.07); alumnos.loc[i, "grado"] = alumnos.loc[i, "grado"].map({1: "I", 2: "II", 3: "III"})
i = muestra(alumnos, 0.04); alumnos.loc[i, "grado"] = alumnos.loc[i, "grado"].map({1: "Primero", 2: "Segundo", 3: "Tercero"})
i = muestra(alumnos, 0.02); alumnos.loc[i, "fecha_nacimiento"] = None
i = muestra(alumnos, 0.006); alumnos.loc[i, "fecha_nacimiento"] = "2031-05-10"
alumnos = pd.concat([alumnos, alumnos.sample(frac=0.01, random_state=1)], ignore_index=True)

# encargados: distancias imposibles, nulos, transporte con variantes de escritura
i = muestra(encargados, 0.01); encargados.loc[i, "distancia_km"] = -1
i = muestra(encargados, 0.006); encargados.loc[i, "distancia_km"] = 999
i = muestra(encargados, 0.05); encargados.loc[i, "nivel_educativo"] = None
i = muestra(encargados, 0.03); encargados.loc[i, "distancia_km"] = None
i = muestra(encargados, 0.06); encargados.loc[i, "medio_transporte"] = encargados.loc[i, "medio_transporte"].str.upper()
i = muestra(encargados, 0.04); encargados.loc[i, "medio_transporte"] = encargados.loc[i, "medio_transporte"].str.lower() + " "

# asistencia: doble envío (offline sin idempotencia), estados mixtos, nulos, fechas no lectivas,
# formato dd/mm/aaaa (transcripción del libro) y alumnos inexistentes
dup = asistencia.sample(frac=0.015, random_state=2).copy()
dup["asistencia_id"] = range(len(asistencia) + 1, len(asistencia) + 1 + len(dup))
asistencia = pd.concat([asistencia, dup], ignore_index=True)
i = muestra(asistencia, 0.02); asistencia.loc[i, "estado"] = asistencia.loc[i, "estado"].map({"P": "Presente", "A": "Ausente", "T": "Tarde"})
i = muestra(asistencia, 0.01); asistencia.loc[i, "estado"] = asistencia.loc[i, "estado"].str.lower() + " "
i = muestra(asistencia, 0.004); asistencia.loc[i, "estado"] = None
i = muestra(asistencia, 0.01); asistencia.loc[i, "fecha"] = pd.to_datetime(asistencia.loc[i, "fecha"]).dt.strftime("%d/%m/%Y")
fines = asistencia.sample(n=180, random_state=3).copy()
fines["fecha"] = (pd.to_datetime(fines["fecha"], dayfirst=True, format="mixed")
                  + pd.to_timedelta((5 - pd.to_datetime(fines["fecha"], dayfirst=True, format="mixed").dt.dayofweek) % 7, unit="D")).dt.date.astype(str)
fines["asistencia_id"] = range(asistencia.asistencia_id.max() + 1, asistencia.asistencia_id.max() + 1 + len(fines))
huerf = asistencia.sample(n=120, random_state=4).copy()
huerf["alumno_id"] = [f"A9{k:04d}" for k in range(len(huerf))]
huerf["asistencia_id"] = range(fines.asistencia_id.max() + 1, fines.asistencia_id.max() + 1 + len(huerf))
asistencia = pd.concat([asistencia, fines, huerf], ignore_index=True).sample(frac=1, random_state=5)

# clima: días sin lectura de la estación
clima = clima.drop(clima.sample(frac=0.03, random_state=6).index)

# ---------------------------------------------------------------- exportar (simula la exportación desde Supabase)
centros.to_csv(OUT / "centros.csv", index=False)
alumnos.to_csv(OUT / "alumnos.csv", index=False)
encargados.to_csv(OUT / "encargados.csv", index=False)
movimientos.to_csv(OUT / "movimientos.csv", index=False)
asistencia.to_csv(OUT / "asistencia.csv", index=False)
clima.to_csv(OUT / "clima.csv", index=False)
for n, d in [("centros", centros), ("alumnos", alumnos), ("encargados", encargados),
             ("movimientos", movimientos), ("asistencia", asistencia), ("clima", clima)]:
    print(f"{n:12s} {len(d):>8,} filas  {d.shape[1]} columnas")
