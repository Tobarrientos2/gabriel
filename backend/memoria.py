"""
Memoria historica SOTA 2026 - sin saturar contexto
Guarda solo hechos servibles (ej: dolar 0.18) con fuente trazable
"""
import json, time, re
from pathlib import Path
from typing import List, Dict, Optional

HIST_FILE = Path("historico.json")

def _cargar() -> Dict:
    if HIST_FILE.exists():
        try:
            return json.loads(HIST_FILE.read_text())
        except:
            return {}
    return {}

def _guardar(data: Dict):
    try:
        HIST_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    except Exception as e:
        print(f"[HIST ERROR] {e}")

def extraer_valor_dolar(texto: str) -> Optional[float]:
    # busca "0.18" en "1 BRL = 0.18 USD" o "17,88 USD" -> 17.88
    m = re.search(r"1\s+Brazilian Real.*?(\d+\.\d+)\s+United States Dollar", texto)
    if m:
        try: return float(m.group(1))
        except: pass
    # fallback: primer decimal con punto
    m2 = re.search(r"(\d+\.\d+)\s*USD", texto)
    if m2:
        try: return float(m2.group(1))
        except: pass
    return None

def guardar_historico(tipo: str, valor: float, fuente: str, query: str):
    data = _cargar()
    if tipo not in data:
        data[tipo] = []
    # dedupe histórico existente por día (colapsa 4x hoy en 1)
    seen = {}
    for e in data[tipo]:
        d = e.get("fecha","")[:10]
        seen[d] = e
    data[tipo] = sorted(seen.values(), key=lambda x: x["fecha"])
    fecha_hoy = time.strftime("%Y-%m-%d", time.gmtime())
    entry = {"fecha": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "valor": valor, "fuente": fuente[:200], "query": query}
    if data[tipo] and data[tipo][-1].get("fecha","")[:10] == fecha_hoy:
        data[tipo][-1] = entry
        print(f"[HIST UPDATE] {tipo} {valor} (mismo día {fecha_hoy})")
    else:
        data[tipo].append(entry)
        print(f"[HIST SAVE] {tipo} {valor} <- {fuente[:60]}")
    data[tipo] = data[tipo][-90:]
    _guardar(data)

def obtener_historico(tipo: str, limite: int = 10) -> List[Dict]:
    data = _cargar()
    vals = data.get(tipo, [])
    return vals[-limite:]

def historico_texto(tipo: str, limite: int = 7) -> str:
    vals = obtener_historico(tipo, limite)
    if not vals:
        return ""
    # formato: 0.17 (28 nov), 0.18 (02 dic)
    parts = []
    for v in vals:
        fecha = v["fecha"][5:10]  # MM-DD
        try:
            # convierte 12-02 -> 02 dic
            m,d = fecha.split("-")
            meses = ["ene","feb","mar","abr","may","jun","jul","ago","sep","oct","nov","dic"]
            parts.append(f"{v['valor']} ({d} {meses[int(m)-1]})")
        except:
            parts.append(f"{v['valor']}")
    return ", ".join(parts)

def debe_guardar(query: str, ctx: str) -> Optional[str]:
    import unicodedata
    def norm(s): return unicodedata.normalize('NFD', s).encode('ascii','ignore').decode().lower()
    q = norm(query)
    # detecta real/dolar/dólar/dollar con o sin acento
    if "real" in q and ("dolar" in q or "dollar" in q):
        v = extraer_valor_dolar(ctx)
        if v: return "dolar_real"
    if "dolar" in q or "dollar" in q or "usd" in q or "brl" in q:
        v = extraer_valor_dolar(ctx)
        if v: return "dolar_real"
    return None
