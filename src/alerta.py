"""Reglas de presentación de la alerta: motivos legibles y acción recomendada para la directora.

Se usan tanto en el notebook como en `src/puntuar_mes.py`, para que el dashboard y la
tabla de Supabase muestren exactamente el mismo texto.
"""
UMBRAL_CRONICO = 0.10


def semaforo(prob, umbral_amarillo, umbral_rojo):
    if prob >= umbral_rojo:
        return "Rojo"
    if prob >= umbral_amarillo:
        return "Amarillo"
    return "Verde"


def motivos(r):
    m = []
    if r.tasa_ausencia >= UMBRAL_CRONICO:
        m.append(f"faltó {r.tasa_ausencia:.0%} de los días este mes")
    if r.meses_cronico_previos >= 2:
        m.append(f"{int(r.meses_cronico_previos)} meses crónicos previos este año")
    if r.racha_max_aus >= 3:
        m.append(f"racha de {int(r.racha_max_aus)} días seguidos ausente")
    if r.distancia_km >= 5:
        m.append(f"vive a {r.distancia_km:.1f} km")
    if r.medio_transporte in ("Bus", "A pie") and r.distancia_km >= 2:
        m.append(f"llega {'en bus' if r.medio_transporte == 'Bus' else 'a pie'}")
    if r.aus_injustificadas >= 2:
        m.append(f"{int(r.aus_injustificadas)} faltas sin justificar")
    if not r.usa_portal:
        m.append("la familia no usa el portal")
    return "; ".join(m[:3]) if m else "historial y contexto del hogar"


def accion(r):
    if r.semaforo == "Verde":
        return "Seguimiento normal"
    if r.racha_max_aus >= 3 or r.aus_injustificadas >= 2:
        return "Llamar al encargado esta semana y acordar compromiso"
    if r.distancia_km >= 5 or r.medio_transporte == "Bus":
        return "Coordinar apoyo de transporte u horario con la familia"
    if not r.usa_portal:
        return "Activar el portal de padres y enviar recordatorios"
    return "Mensaje preventivo al encargado y revisar al cierre de la 2.ª semana"
