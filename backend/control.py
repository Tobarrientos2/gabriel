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
    """Solo ofrecer ayuda si hay tool o pregunta explícita"""
    low = texto_usuario.lower()
    pregunta = "?" in texto_usuario or "ayuda" in low or "qué hago" in low or "que hago" in low
    return tool_disponible or pregunta

def guard_respuesta(texto_usuario: str, respuesta_llm: str, tool_disponible: bool) -> str:
    """
    Viaducto: si respuesta no pasa reglas, la corrige de forma determinista
    Retorna respuesta que sí pasa o la original si ya pasa
    """
    # Si hay tool, no aplicar guard de ofrecer ayuda (el tool ya es ayuda)
    if tool_disponible:
        # Solo chequear largo y baneado
        if not pasa_largo(respuesta_llm):
            # Truncar sin perder sentido
            palabras = respuesta_llm.split()
            return " ".join(palabras[:MAX_PALABRAS])
        if tiene_baneado(respuesta_llm):
            return "Ok, guardado."
        return respuesta_llm

    # Sin tool: no debe ofrecer ayuda a menos que deba
    if not debe_ofrecer_ayuda(texto_usuario, False):
        # Si LLM ofreció ayuda sin deber, reemplazar por guardado
        low = respuesta_llm.lower()
        ofrece = any(x in low for x in ["puedo ayudarte", "quieres que", "te ayudo", "necesitas ayuda"])
        if ofrece or tiene_baneado(respuesta_llm) or not pasa_largo(respuesta_llm):
            return "Ok, guardado."
        return respuesta_llm

    # Debe ofrecer ayuda pero aún chequear baneado y largo
    if tiene_baneado(respuesta_llm):
        return "Ok, ¿en qué te ayudo? Termina con pues."
    if not pasa_largo(respuesta_llm):
        palabras = respuesta_llm.split()
        return " ".join(palabras[:MAX_PALABRAS])
    return respuesta_llm

# Para DSPy futuro: ejemplos para compilar prompt
EJEMPLOS_EVAL = [
    ("hoy fue un día más o menos pues", "Ok, guardado."),
    ("agenda reunión mañana pues", "tool:agendar"),  # debe ir a tool, no a chat
]
