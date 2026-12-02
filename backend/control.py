"""
Core MVP control objetivo - viaducto para futuro
No prompt largo, solo 3 reglas verificables + guard
"""
import re

# Baneo léxico performativo
BANEADO = [
    "siento escuchar",
    "lamento escuchar",
    "aquí estoy",
    "cuéntame más",
    "¿cómo te sientes",
    "estoy aquí para ti",
]

MAX_PALABRAS = 22

def es_pues(texto: str) -> bool:
    t = texto.strip().lower()
    return t == "pues" or t == "pués" or t.endswith(" pues") or t.endswith(" pués")

def pasa_largo(texto: str) -> bool:
    return len(texto.split()) <= MAX_PALABRAS

def tiene_baneado(texto: str) -> bool:
    low = texto.lower()
    return any(b in low for b in BANEADO)

def debe_ofrecer_ayuda(texto_usuario: str, tool_disponible: bool) -> bool:
    """Solo ofrecer ayuda si hay tool o pregunta explícita o pedido directo como chiste/vida"""
    low = texto_usuario.lower()
    pregunta = "?" in texto_usuario or "ayuda" in low or "qué hago" in low or "que hago" in low or "cuéntame" in low or "chiste" in low or "vida" in low or "qué es" in low or "que es" in low
    return tool_disponible or pregunta

def guard_respuesta(texto_usuario: str, respuesta_llm: str, tool_disponible: bool) -> str:
    """
    Viaducto MVP: guarda largo y baneado, pero deja pasar chiste/vida y Ok guardado
    """
    # Siempre chequear baneado y largo primero
    if tiene_baneado(respuesta_llm):
        return "Ok, guardado."
    if not pasa_largo(respuesta_llm):
        palabras = respuesta_llm.split()
        trunc = " ".join(palabras[:MAX_PALABRAS])
        # Si truncado aún tiene sentido, devolverlo, si no, guardado
        return trunc if len(trunc.split()) >= 3 else "Ok, guardado."

    # Sin tool y sin pregunta/chiste/vida: no ofrecer ayuda, solo guardar
    if not tool_disponible and not debe_ofrecer_ayuda(texto_usuario, False):
        low = respuesta_llm.lower()
        ofrece = any(x in low for x in ["puedo ayudarte", "quieres que", "te ayudo", "necesitas ayuda", "¿en qué te ayudo", "cuéntame", "cuentame", "qué pasó"])
        if ofrece:
            return "Ok, guardado."
    return respuesta_llm

# Para DSPy futuro: ejemplos para compilar prompt - eval acota si responde como quieres
# tesis: DeBondt-Thaler mean reversion, GARCH - z-score y bandas
EJEMPLOS_EVAL = [
    ("hoy fue un día más o menos pues", "Ok, guardado."),
    ("agenda reunión mañana pues", "tool:agendar"),
    ("a cuánto está el real a dolar hoy? Me conviene cambiar? pues", "tool:buscar_web es_consejo:true historico:dolar_real referencia:vs z:"),
    ("cómo le fue hoy a palmeiras? pues", "tool:buscar_web"),
    ("a cuánto está el real a dolar hoy pues", "tool:buscar_web historico:dolar_real"),  # sin consejo no exige vs
]
