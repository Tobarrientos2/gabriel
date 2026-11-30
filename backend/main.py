"""
CEREBRO DE GABRIEL - MVP cavernícola
Yo escuchar, yo pensar, yo usar tool, yo responder.
"""
from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import os
from typing import Optional

app = FastAPI(title="Grabriel Cerebro MVP")

# --- TOOLS DE PRUEBA (cavernícola) ---
# Yo tener 2 tools simples. Tu cambiar luego.

TOOLS = {
    "prender_luz": {
        "description": "Prender o apagar luz",
        "params": ["lugar", "estado"]
    },
    "agendar": {
        "description": "Agendar recordatorio",
        "params": ["texto", "cuando"]
    },
    "clima": {
        "description": "Decir clima",
        "params": ["ciudad"]
    }
}

# Memoria simple
memoria = []

class TextoEntrada(BaseModel):
    texto: str
    origen: Optional[str] = "reloj"

@app.get("/")
def saludar():
    return {"mensaje": "Yo soy Grabriel. Yo listo. Di ey gabriel."}

@app.get("/tools")
def listar_tools():
    """Para que Gemini u otro pueda ver tus tools"""
    return TOOLS

@app.post("/ask")
async def ask(entrada: TextoEntrada):
    """
    MVP MAS SIMPLE: Reloj manda texto, cerebro responde.
    Sin audio aún. Texto -> Tool -> Respuesta
    """
    texto = entrada.texto.lower()
    print(f"[RELOJ DICE]: {texto}")

    # LOGICA CAVERNICOLA - detectar intención
    respuesta = ""
    tool_usada = None
    datos_tool = {}

    if "luz" in texto or "prender" in texto or "apagar" in texto:
        estado = "prendida" if "prender" in texto or "encender" in texto else "apagada"
        lugar = "casa"
        if "cocina" in texto: lugar = "cocina"
        if "pieza" in texto: lugar = "pieza"
        tool_usada = "prender_luz"
        datos_tool = {"lugar": lugar, "estado": estado}
        respuesta = f"Listo. Luz de {lugar} {estado}."
        # AQUI TU CONECTAS TU TOOL REAL
        # ej: requests.post("https://tu-casa.com/api/luz", json=datos_tool)

    elif "agenda" in texto or "recordar" in texto or "reunión" in texto:
        tool_usada = "agendar"
        datos_tool = {"texto": entrada.texto, "cuando": "ahora"}
        respuesta = f"Agendado: {entrada.texto}"
        memoria.append(datos_tool)

    elif "clima" in texto or "tiempo" in texto:
        tool_usada = "clima"
        datos_tool = {"ciudad": "santiago"}
        respuesta = "En Santiago hace 22 grados y está soleado. (tool de prueba)"

    elif "hola" in texto or "ey gabriel" in texto:
        respuesta = "Hola. Yo escuchar. Dime qué hacer."

    else:
        # No hay tool: respuesta generativa tipo "ups" con voz asistente
        # Aquí irá tu LLM generativo real (OpenAI/Gemini) con memoria de sesión
        ups_variants = [
            f"Ups, no pille bien eso de '{entrada.texto}'. ¿Me lo dices de nuevo y terminas con pues?",
            "Ups, no tengo tool para eso. ¿Cómo lo digo? Termina con pues cuando sea todo.",
            f"Ups, no caché '{entrada.texto}'. Repítemelo y cierra con pues."
        ]
        # Simple hash para variar sin LLM aún
        idx = len(entrada.texto) % len(ups_variants)
        respuesta = ups_variants[idx]

    return {
        "texto_entrada": entrada.texto,
        "respuesta": respuesta,
        "tool_usada": tool_usada,
        "datos_tool": datos_tool
    }

@app.post("/ask-audio")
async def ask_audio(file: UploadFile = File(...)):
    """
    Para cuando reloj manda audio wav.
    MVP: por ahora solo devuelve texto simulando STT.
    Segundo paso: conectar Whisper.
    """
    # Guardar audio temporal
    contenido = await file.read()
    print(f"[AUDIO RECIBIDO]: {len(contenido)} bytes")
    # TODO: conectar Whisper API aquí
    # texto = whisper.transcribe(contenido)
    texto_simulado = "prender luz cocina"  # para probar e2e sin Whisper
    return await ask(TextoEntrada(texto=texto_simulado))

# Para conectar con Gemini Function Calling / MCP
@app.post("/mcp/call")
async def mcp_call(tool: str = Form(...), params: str = Form(...)):
    """Endpoint que Gemini puede llamar"""
    import json
    try:
        p = json.loads(params)
    except:
        p = {"raw": params}
    print(f"[GEMINI LLAMA TOOL]: {tool} con {p}")
    return {"ok": True, "tool": tool, "resultado": f"Tool {tool} ejecutada con {p}"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    print(f"=== GABRIEL CEREBRO CORRIENDO EN PUERTO {port} ===")
    print("Prueba: curl -X POST http://localhost:8000/ask -H 'Content-Type: application/json' -d '{\"texto\":\"ey gabriel prende luz cocina\"}'")
    uvicorn.run(app, host="0.0.0.0", port=port)
