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
import memoria

app = FastAPI(title="Grabriel Cerebro SOTA 2026")
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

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

SESSIONS_FILE = Path("/data/sesiones.json") if Path("/data").exists() else Path("sesiones.json")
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

def buscar_web_real(query: str) -> tuple:
    """SearchAPI.io primario + Firecrawl fallback -> (ctx, fuentes clickeables)"""
    def searchapi(q: str):
        api_key = os.environ.get("SEARCHAPI_KEY", "oX69WvjXF9SGuSqs6TPd6AEm")
        try:
            r = requests.get("https://www.searchapi.io/api/v1/search", params={"engine":"google","q":q,"api_key": api_key}, timeout=6)
            if r.status_code != 200:
                print(f"[SEARCHAPI FAIL] {r.status_code} {r.text[:200]}")
                return "", []
            d = r.json()
            parts = []
            fuentes = []
            if "sports_results" in d and d["sports_results"]:
                sr = d["sports_results"]
                gs = sr.get("game_spotlight",{})
                if gs:
                    parts.append(f"{gs.get('league','')} {gs.get('date','')} {gs.get('time','')} {' vs '.join([t.get('name','') for t in gs.get('teams',[])])} {gs.get('stadium','')}")
            if "answer_box" in d and d["answer_box"]:
                ab = d["answer_box"]
                if isinstance(ab, dict):
                    parts.append(str(ab.get("answer") or ab.get("snippet") or "")[:200])
            if "organic_results" in d and d["organic_results"]:
                for o in d["organic_results"][:2]:
                    parts.append(f"{o.get('title','')} - {o.get('snippet','')[:120]}")
                    fuentes.append({"title": o.get('title','')[:60], "url": o.get('link',''), "snippet": o.get('snippet','')[:120]})
            ctx = " | ".join([p for p in parts if p])[:600]
            if ctx:
                print(f"[SEARCHAPI] {q} -> {ctx[:120]}")
            return ctx, fuentes
        except Exception as e:
            print(f"[SEARCHAPI ERROR] {e}")
            return "", []

    def firecrawl(q: str):
        api_key = os.environ.get("FIRECRAWL_API_KEY", "fc-512596f104264faf8365f9dccd8cdd12")
        try:
            r = requests.post("https://api.firecrawl.dev/v2/search", headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}, json={"query": q, "limit": 3}, timeout=8)
            if r.status_code != 200:
                print(f"[FIRECRAWL FAIL] {r.status_code} {r.text[:200]}")
                return "", []
            d = r.json()
            web = d.get("data",{}).get("web",[]) if isinstance(d.get("data"), dict) else d.get("data",[]) if isinstance(d.get("data"), list) else []
            if not web and isinstance(d.get("data"), list):
                web = d["data"]
            parts = []
            fuentes = []
            for w in web[:2]:
                parts.append(f"{w.get('title','')} - {w.get('description','')[:120]}")
                fuentes.append({"title": w.get('title','')[:60], "url": w.get('url',''), "snippet": w.get('description','')[:120]})
            ctx = " | ".join(parts)[:600]
            if ctx:
                print(f"[FIRECRAWL] {q} -> {ctx[:120]}")
            return ctx, fuentes
        except Exception as e:
            print(f"[FIRECRAWL ERROR] {e}")
            return "", []

    ctx, fuentes = searchapi(query)
    if ctx and len(ctx) > 20:
        return ctx, fuentes
    print(f"[SEARCHAPI vacío, probando Firecrawl] {query}")
    ctx2, fuentes2 = firecrawl(query)
    return ctx2, fuentes2

def ejecutar_tool(nombre: str, args: dict) -> str:
    if nombre == "prender_luz":
        lugar = args.get("lugar", "casa")
        estado = args.get("estado", "prendida")
        return f"Listo. Luz de {lugar} {estado}."
    if nombre == "agendar":
        return f"Agendado: {args.get('texto','')}"
    if nombre == "buscar_web":
        q = args.get("query", "")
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
                json={"model": "openai/gpt-oss-20b", "messages": msgs, "tools": TOOLS_DEF, "tool_choice": "auto", "temperature": 0.7, "max_tokens": 500},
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
                    # buscar_web con SearchAPI.io real + historico + pensamiento trazable
                    if raw_tool.startswith("__BUSCAR_WEB__:"):
                        q = raw_tool[len("__BUSCAR_WEB__:"):]
                        ctx, fuentes = buscar_web_real(q)
                        # guardar historico + estadística tesis (media, σ, z, bandas)
                        tipo_hist = memoria.debe_guardar(q, ctx)
                        historico_txt = ""
                        historico_vals = []
                        estad = None
                        if tipo_hist:
                            v = memoria.extraer_valor(ctx, tipo_hist)
                            if v:
                                memoria.guardar_historico(tipo_hist, v, ctx[:200], q)
                            historico_vals = memoria.obtener_historico(tipo_hist, 30)
                            historico_txt = memoria.historico_texto(tipo_hist, 7)
                            estad = memoria.estadistica(tipo_hist, 7)
                        # SOTA ReAct: si es consejo y el historico es pobre (solo hoy), busca histórico real en web
                        ctx_hist = ""
                        fuentes_hist = []
                        es_consejo_tmp = any(k in texto for k in ["conviene", "debo", "recomiendas", "hace sentido"])
                        if es_consejo_tmp and tipo_hist and len(historico_vals) < 3:
                            ctx_hist, fuentes_hist = buscar_web_real(f"{q} historico noviembre 2026 tendencia")
                            if ctx_hist:
                                print(f"[HIST SEARCH] {q} -> {ctx_hist[:80]}")
                        else:
                            ctx_hist, fuentes_hist = "", []
                        # prompt con histórico + estadística tesis
                        if ctx:
                            base = f"Con esta info web: {ctx}."
                            if estad:
                                base += f" Estadística 7d: media={estad['media']} σ={estad['sigma']} z={estad['z']} bandas [{estad['banda_inf']}-{estad['banda_sup']}] percentil {estad['percentil']}% ({estad['texto']})."
                            elif historico_txt:
                                base += f" Histórico: {historico_txt}."
                            if ctx_hist:
                                base += f" Tendencia web: {ctx_hist[:250]}."
                            es_consejo = any(k in texto for k in ["conviene", "debo", "recomiendas", "hace sentido"])
                            if es_consejo and estad:
                                # tesis DeBondt-Thaler mean reversion: z>1.5 caro, z<-1.5 barato
                                prompt2 = f"{base} Responde sobre: {q}. Da valor hoy y consejo usando z-score: si z>1.5 caro no conviene, si z<-1.5 barato conviene, si |z|<0.5 normal. Di 'z=X vs media Y' breve. Max 22 palabras."
                            elif es_consejo and (historico_txt or ctx_hist):
                                prompt2 = f"{base} Responde sobre: {q}. Da valor y di 'vs X al Y' comparado. Max 22 palabras."
                            else:
                                prompt2 = f"{base} Responde directo y útil sobre: {q}. Max 22 palabras."
                        else:
                            prompt2 = f"Responde breve (max 22 palabras) sobre: {q}"
                        r2 = requests.post(
                            "https://api.groq.com/openai/v1/chat/completions",
                            headers={"Authorization": f"Bearer {groq_key}", "Content-Type": "application/json"},
                            json={"model": "openai/gpt-oss-20b", "messages": msgs + [{"role":"user","content": prompt2}], "temperature": 0.7, "max_tokens": 500},
                            timeout=12
                        )
                        pensamiento = ""
                        if r2.status_code == 200:
                            j2 = r2.json()
                            raw = j2["choices"][0]["message"].get("content","").strip() or f"Sobre {q}, no tengo dato."
                            pensamiento = j2["choices"][0]["message"].get("reasoning","")[:300] if j2["choices"][0]["message"].get("reasoning") else ""
                        else:
                            raw = f"Sobre {q}, no tengo dato."
                        respuesta = control_core.guard_respuesta(entrada.texto, raw, True)
                        tool_usada = fname
                        es_consejo_out = any(k in texto for k in ["conviene", "debo", "recomiendas"])
                        todas_fuentes = fuentes + fuentes_hist
                        datos_tool = {"query": q, "context": ctx[:300], "context_hist": ctx_hist[:300], "fuentes": todas_fuentes[:3], "es_consejo": es_consejo_out, "historico": historico_vals, "historico_txt": historico_txt, "estadistica": estad, "pensamiento": pensamiento[:300]}
                        print(f"[GROQ TOOL buscar_web] {q} -> {respuesta} | estad z={estad['z'] if estad else '—'} | ctx:{ctx[:40]} | hist:{historico_txt[:40]}")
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
                                json={"model": "openai/gpt-oss-20b", "messages": [{"role":"system","content":"Eres Grabriel, reloj Tomás. Max 22 palabras, español chileno simple, útil. Si piden chiste, cuenta uno."},{"role":"user","content": fallback_q}], "temperature": 0.8, "max_tokens": 500},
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
