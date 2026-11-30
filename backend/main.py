"""
CEREBRO DE GABRIEL - MVP cavernícola
Yo escuchar, yo pensar, yo usar tool, yo responder.
"""
from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import os
import requests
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

# Memoria simple + sesiones persistentes
import json
import time
from pathlib import Path

SESSIONS_FILE = Path("sesiones.json")
sesiones = {}  # id -> {"mensajes": [], "creado": ts, "actualizado": ts}
sesion_actual_id = "default"

def cargar_sesiones():
    global sesiones, sesion_actual_id
    if SESSIONS_FILE.exists():
        try:
            data = json.loads(SESSIONS_FILE.read_text())
            sesiones = data.get("sesiones", {})
            sesion_actual_id = data.get("actual", "default")
            print(f"[SESIONES CARGADAS] {len(sesiones)} sesiones, actual={sesion_actual_id}")
        except Exception as e:
            print(f"[SESIONES ERROR] {e}")
            sesiones = {"default": {"mensajes": [], "creado": time.time(), "actualizado": time.time()}}
    else:
        sesiones = {"default": {"mensajes": [], "creado": time.time(), "actualizado": time.time()}}

def guardar_sesiones():
    try:
        SESSIONS_FILE.write_text(json.dumps({"sesiones": sesiones, "actual": sesion_actual_id}, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"[GUARDAR SESIONES ERROR] {e}")

cargar_sesiones()
memoria = []  # compat vieja

class TextoEntrada(BaseModel):
    texto: str
    origen: Optional[str] = "reloj"
    sesion_id: Optional[str] = None  # si reloj manda id, usar ese; si no, usa actual

@app.get("/")
def saludar():
    return {"mensaje": "Yo soy Grabriel. Yo listo. Di ey gabriel."}

@app.get("/tools")
def listar_tools():
    """Para que Gemini u otro pueda ver tus tools"""
    return TOOLS

@app.get("/sesiones")
def listar_sesiones():
    """Lista todas las sesiones para el menú del reloj"""
    return {"actual": sesion_actual_id, "sesiones": {k: {"mensajes": v["mensajes"][-10:], "total": len(v["mensajes"]), "actualizado": v["actualizado"]} for k,v in sesiones.items()}}

@app.post("/sesion/nueva")
async def nueva_sesion(nombre: Optional[str] = None):
    global sesion_actual_id
    import uuid
    nid = nombre or f"sesion-{int(time.time())}"
    if nid in sesiones:
        nid = f"{nid}-{uuid.uuid4().hex[:4]}"
    sesiones[nid] = {"mensajes": [], "creado": time.time(), "actualizado": time.time()}
    sesion_actual_id = nid
    guardar_sesiones()
    return {"ok": True, "sesion_id": nid}

@app.post("/sesion/seleccionar")
async def seleccionar_sesion(sesion_id: str = Form(...)):
    global sesion_actual_id
    if sesion_id not in sesiones:
        return JSONResponse({"ok": False, "error": "no existe"}, status_code=404)
    sesion_actual_id = sesion_id
    guardar_sesiones()
    return {"ok": True, "sesion_id": sesion_actual_id}

@app.post("/ask")
async def ask(entrada: TextoEntrada):
    """
    MVP con memoria de sesión persistente.
    - Acumula hasta pues ya lo hace el reloj, aquí solo responde.
    - Si dice "otra cosa" -> nueva sesión
    - Guarda todo en sesiones.json para sobrevivir 1 hora+ y reinicios
    """
    global sesion_actual_id
    # Resolver sesión
    sid = entrada.sesion_id or sesion_actual_id
    if sid not in sesiones:
        sesiones[sid] = {"mensajes": [], "creado": time.time(), "actualizado": time.time()}
        sesion_actual_id = sid
    # "otra cosa" -> nueva sesión
    texto_raw = entrada.texto
    texto = texto_raw.lower()
    if "otra cosa" in texto:
        # Crear nueva sesión y responder con confirmación
        import uuid
        nid = f"sesion-{int(time.time())}"
        sesiones[nid] = {"mensajes": [], "creado": time.time(), "actualizado": time.time()}
        sesion_actual_id = nid
        guardar_sesiones()
        print(f"[NUEVA SESION] otra cosa -> {nid}")
        return {
            "texto_entrada": texto_raw,
            "respuesta": "Ok, nueva sesión. ¿Qué quieres ahora? Termina con pues.",
            "tool_usada": "nueva_sesion",
            "datos_tool": {"sesion_id": nid},
            "sesion_id": nid
        }
    print(f"[RELOJ DICE][{sid}]: {texto}")
    # Guardar user msg en memoria de sesión
    sesiones[sid]["mensajes"].append({"rol": "user", "texto": texto_raw, "ts": time.time()})
    sesiones[sid]["actualizado"] = time.time()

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
        # No hay tool: intentar Groq IA real con memoria, fallback a ups mock
        groq_key = os.environ.get("GROQ_API_KEY", "")
        if groq_key:
            try:
                # Construir historial para Groq (últimos 10 msgs de la sesión)
                historial = sesiones[sid]["mensajes"][-10:]
                mensajes_groq = [{"role": "system", "content": "Eres Grabriel, asistente del reloj Galaxy Watch Ultra 2 de Tomás. Respondes corto, útil, en español chileno simple, como caveman pero inteligente. Usas memoria de la sesión. Si no sabes, di ups breve y pide que repita terminando con pues. No digas 'yo entender'."}]
                for m in historial:
                    rol = "assistant" if m["rol"] == "assistant" else "user"
                    mensajes_groq.append({"role": rol, "content": m["texto"]})
                # Asegurar último user es el actual (ya está en historial)
                r = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
                    json={"model": "llama-3.1-8b-instant", "messages": mensajes_groq, "temperature": 0.7, "max_tokens": 200},
                    timeout=8
                )
                if r.status_code == 200:
                    respuesta = r.json()["choices"][0]["message"]["content"].strip()
                    print(f"[GROQ OK] {respuesta[:80]}")
                else:
                    print(f"[GROQ FAIL] {r.status_code} {r.text[:200]}")
                    raise Exception(f"Groq {r.status_code}")
            except Exception as e:
                print(f"[GROQ ERROR] {e}, fallback ups")
                ups_variants = [
                    f"Ups, no pille bien eso de '{entrada.texto}'. ¿Me lo dices de nuevo y terminas con pues?",
                    "Ups, no tengo tool para eso. ¿Cómo lo digo? Termina con pues cuando sea todo.",
                    f"Ups, no caché '{entrada.texto}'. Repítemelo y cierra con pues."
                ]
                idx = len(entrada.texto) % len(ups_variants)
                respuesta = ups_variants[idx]
        else:
            ups_variants = [
                f"Ups, no pille bien eso de '{entrada.texto}'. ¿Me lo dices de nuevo y terminas con pues?",
                "Ups, no tengo tool para eso. ¿Cómo lo digo? Termina con pues cuando sea todo.",
                f"Ups, no caché '{entrada.texto}'. Repítemelo y cierra con pues."
            ]
            idx = len(entrada.texto) % len(ups_variants)
            respuesta = ups_variants[idx]

    # Guardar respuesta en memoria de sesión
    sesiones[sid]["mensajes"].append({"rol": "assistant", "texto": respuesta, "tool": tool_usada, "ts": time.time()})
    sesiones[sid]["actualizado"] = time.time()
    guardar_sesiones()
    # Para menú: devolver historial resumido
    return {
        "texto_entrada": entrada.texto,
        "respuesta": respuesta,
        "tool_usada": tool_usada,
        "datos_tool": datos_tool,
        "sesion_id": sid,
        "historial_len": len(sesiones[sid]["mensajes"])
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
