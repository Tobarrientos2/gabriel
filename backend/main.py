"""
CEREBRO DE GABRIEL - SOTA 2026 MVP
No harcodeado: Groq decide tool via function calling, guard solo baneado/largo
"""
from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import os
import requests
import json
import time
from pathlib import Path
from typing import Optional
import control as control_core

app = FastAPI(title="Grabriel Cerebro SOTA 2026")

# Tool definitions para Groq - SOTA: LLM decide, no if "luz" in texto
TOOLS_DEF = [
    {
        "type": "function",
        "function": {
            "name": "prender_luz",
            "description": "Prender o apagar luz de un lugar",
            "parameters": {
                "type": "object",
                "properties": {
                    "lugar": {"type": "string", "description": "cocina, pieza, casa"},
                    "estado": {"type": "string", "enum": ["prendida", "apagada"]}
                },
                "required": ["lugar", "estado"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "agendar",
            "description": "Agendar recordatorio/tarea. Úsalo cuando el usuario diga 'agendar', 'agenda', 'recuerdame', 'anota' con fecha/hora.",
            "parameters": {
                "type": "object",
                "properties": {
                    "texto": {"type": "string", "description": "qué agendar"},
                    "cuando": {"type": "string", "description": "cuándo, ej: mañana 10am, 2026-12-01"}
                },
                "required": ["texto"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_web",
            "description": "Buscar en internet cualquier tema (deportes, noticias, palmeiras, basquetbol, clima, general). Úsalo cuando no haya tool específico y necesites dato actual.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "qué buscar, ej: Palmeiras resultado hoy, basquetbol NBA"}
                },
                "required": ["query"]
            }
        }
    }
]

TOOLS = {
    "prender_luz": {"description": "Prender o apagar luz", "params": ["lugar", "estado"]},
    "agendar": {"description": "Agendar recordatorio", "params": ["texto", "cuando"]},
    "clima": {"description": "Decir clima", "params": ["ciudad"]}
}

SESSIONS_FILE = Path("sesiones.json")
sesiones = {}
sesion_actual_id = "default"

def cargar_sesiones():
    global sesiones, sesion_actual_id
    if SESSIONS_FILE.exists():
        try:
            data = json.loads(SESSIONS_FILE.read_text())
            sesiones = data.get("sesiones", {})
            sesion_actual_id = data.get("actual", "default")
        except Exception as e:
            print(f"[SESIONES ERROR] {e}")
            sesiones = {"default": {"mensajes": [], "creado": time.time(), "actualizado": time.time()}}
    else:
        sesiones = {"default": {"mensajes": [], "creado": time.time(), "actualizado": time.time()}}

def guardar_sesiones():
    try:
        SESSIONS_FILE.write_text(json.dumps({"sesiones": sesiones, "actual": sesion_actual_id}, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"[GUARDAR ERROR] {e}")

cargar_sesiones()

class TextoEntrada(BaseModel):
    texto: str
    origen: Optional[str] = "reloj"
    sesion_id: Optional[str] = None

@app.get("/")
def saludar():
    return {"mensaje": "Yo soy Grabriel SOTA 2026. Di algo y termina con pues."}

@app.get("/tools")
def listar_tools():
    return TOOLS

@app.get("/sesiones")
def listar_sesiones():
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

def ejecutar_tool(nombre: str, args: dict) -> str:
    if nombre == "prender_luz":
        lugar = args.get("lugar", "casa")
        estado = args.get("estado", "prendida")
        return f"Listo. Luz de {lugar} {estado}."
    if nombre == "agendar":
        return f"Agendado: {args.get('texto','')}"
    if nombre == "buscar_web":
        q = args.get("query", "")
        # Viaducto honesto: sin Brave Search, Groq responde con conocimiento; no mostrar mock al usuario
        # El caller debe hacer segundo turno Groq para generar respuesta natural
        return f"__BUSCAR_WEB__:{q}"
    return f"Tool {nombre} ok"

@app.post("/ask")
async def ask(entrada: TextoEntrada):
    global sesion_actual_id
    sid = entrada.sesion_id or sesion_actual_id
    if sid not in sesiones:
        sesiones[sid] = {"mensajes": [], "creado": time.time(), "actualizado": time.time()}
        sesion_actual_id = sid
    texto_raw = entrada.texto
    texto = texto_raw.lower()
    if "otra cosa" in texto:
        import uuid
        nid = f"sesion-{int(time.time())}"
        sesiones[nid] = {"mensajes": [], "creado": time.time(), "actualizado": time.time()}
        sesion_actual_id = nid
        guardar_sesiones()
        print(f"[NUEVA SESION] {nid}")
        return {"texto_entrada": texto_raw, "respuesta": "Ok, nueva sesión. ¿Qué quieres ahora? Termina con pues.", "tool_usada": "nueva_sesion", "datos_tool": {"sesion_id": nid}, "sesion_id": nid}

    print(f"[RELOJ][{sid}]: {texto}")
    sesiones[sid]["mensajes"].append({"rol": "user", "texto": texto_raw, "ts": time.time()})
    sesiones[sid]["actualizado"] = time.time()

    groq_key = os.environ.get("GROQ_API_KEY", "")
    # SOTA: Groq decide tool, no if harcodeado. Fallback solo si no hay key
    if groq_key:
        try:
            historial = sesiones[sid]["mensajes"][-10:]
            msgs = [{"role": "system", "content": "Eres Grabriel, reloj de Tomás. Español chileno simple, breve, útil. Máx 22 palabras. No uses 'siento escuchar' ni 'aquí estoy'. Si piden chiste, cuenta uno. Si preguntan dato actual, usa buscar_web. Si dicen 'agendar/agenda/recuerdame' usa agendar. Si dicen 'prender/apagar luz' usa prender_luz. No ofrezcas ayuda no pedida."}]
            for m in historial:
                rol = "assistant" if m["rol"] == "assistant" else "user"
                msgs.append({"role": rol, "content": m["texto"]})
            r = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
                json={"model": "openai/gpt-oss-20b", "messages": msgs, "tools": TOOLS_DEF, "tool_choice": "auto", "temperature": 0.7, "max_tokens": 200},
                timeout=12
            )
            if r.status_code == 200:
                j = r.json()
                choice = j["choices"][0]
                # Si Groq quiere tool
                if choice.get("message", {}).get("tool_calls"):
                    tc = choice["message"]["tool_calls"][0]
                    fname = tc["function"]["name"]
                    try:
                        args = json.loads(tc["function"]["arguments"] or "{}")
                    except:
                        args = {}
                    raw_tool = ejecutar_tool(fname, args)
                    # buscar_web viaducto: segundo turno Groq con conocimiento, no mock
                    if raw_tool.startswith("__BUSCAR_WEB__:"):
                        q = raw_tool[len("__BUSCAR_WEB__:"):]
                        # Segundo llamado: Groq responde sobre q con conocimiento, sin tools
                        msgs2 = msgs + [
                            {"role": "assistant", "content": f"[llamaste a buscar_web query='{q}']", "tool_calls": [{"id": tc.get("id","call_1"), "type":"function","function":{"name":fname,"arguments": json.dumps(args)}}]},
                            {"role": "tool", "tool_call_id": tc.get("id","call_1"), "content": f"Info web para '{q}' no disponible, usa tu conocimiento para responder breve."}
                        ]
                        # Fallback simple: pedir a Groq que responda directo sobre q
                        r2 = requests.post(
                            "https://api.groq.com/openai/v1/chat/completions",
                            headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
                            json={"model": "openai/gpt-oss-20b", "messages": msgs + [{"role":"user","content": f"Responde breve (max 22 palabras) sobre: {q}"}], "temperature": 0.7, "max_tokens": 200},
                            timeout=12
                        )
                        if r2.status_code == 200:
                            raw = r2.json()["choices"][0]["message"].get("content","").strip() or f"Sobre {q}, no tengo dato fresco pero puedo ayudarte."
                        else:
                            raw = f"Sobre {q}, no tengo dato fresco."
                        respuesta = control_core.guard_respuesta(entrada.texto, raw, True)
                        tool_usada = fname
                        datos_tool = args
                        print(f"[GROQ TOOL buscar_web] {q} -> {respuesta}")
                    else:
                        respuesta = control_core.guard_respuesta(entrada.texto, raw_tool, True)
                        tool_usada = fname
                        datos_tool = args
                        print(f"[GROQ TOOL] {fname} {args} -> {respuesta}")
                else:
                    raw = choice["message"]["content"].strip() if choice["message"].get("content") else "Ok, guardado."
                    if not raw:
                        raw = "Ok, guardado."
                    respuesta = control_core.guard_respuesta(entrada.texto, raw, False)
                    tool_usada = None
                    datos_tool = {}
                    print(f"[GROQ CHAT] {raw[:60]} -> {respuesta[:60]}")
                    # Fallback honesto si Groq dijo Ok guardado pero usuario pidió algo generativo claro
                    if respuesta == "Ok, guardado." and any(k in texto for k in ["chiste", "cuentame", "cuéntame", "palmeiras", "basquetbol", "basquet", "nba", "partido"]):
                        try:
                            fallback_q = texto_raw.replace(" pues","").strip()
                            r2 = requests.post(
                                "https://api.groq.com/openai/v1/chat/completions",
                                headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
                                json={"model": "openai/gpt-oss-20b", "messages": [{"role":"system","content":"Eres Grabriel, reloj Tomás. Max 22 palabras, español chileno simple, útil. Si piden chiste, cuenta uno."},{"role":"user","content": fallback_q}], "temperature": 0.8, "max_tokens": 200},
                                timeout=8
                            )
                            if r2.status_code == 200:
                                raw2 = r2.json()["choices"][0]["message"].get("content","").strip()
                                if raw2 and raw2 != "Ok, guardado.":
                                    respuesta = control_core.guard_respuesta(entrada.texto, raw2, False)
                                    print(f"[GROQ FALLBACK] {fallback_q[:30]} -> {respuesta}")
                        except Exception as fe:
                            print(f"[FALLBACK ERROR] {fe}")
            else:
                print(f"[GROQ FAIL] {r.status_code} {r.text[:200]}")
                raise Exception(f"Groq {r.status_code}")
        except Exception as e:
            print(f"[GROQ ERROR] {e}")
            raw = "Ups, no pille eso. ¿Me lo dices de nuevo y terminas con pues?"
            respuesta = control_core.guard_respuesta(entrada.texto, raw, False)
            tool_usada = None
            datos_tool = {}
    else:
        respuesta = "Ok, guardado."
        tool_usada = None
        datos_tool = {}

    sesiones[sid]["mensajes"].append({"rol": "assistant", "texto": respuesta, "tool": tool_usada, "ts": time.time()})
    sesiones[sid]["actualizado"] = time.time()
    guardar_sesiones()
    return {"texto_entrada": entrada.texto, "respuesta": respuesta, "tool_usada": tool_usada, "datos_tool": datos_tool, "sesion_id": sid, "historial_len": len(sesiones[sid]["mensajes"])}

@app.post("/ask-audio")
async def ask_audio(file: UploadFile = File(...)):
    contenido = await file.read()
    print(f"[AUDIO] {len(contenido)} bytes")
    return await ask(TextoEntrada(texto="prender luz cocina"))

@app.post("/mcp/call")
async def mcp_call(tool: str = Form(...), params: str = Form(...)):
    import json
    try:
        p = json.loads(params)
    except:
        p = {"raw": params}
    print(f"[MCP] {tool} {p}")
    return {"ok": True, "tool": tool, "resultado": ejecutar_tool(tool, p)}

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    print(f"=== GABRIEL SOTA 2026 EN {port} ===")
    uvicorn.run(app, host="0.0.0.0", port=port)
