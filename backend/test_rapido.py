"""
Test rápido SOTA 2026 - valida cerebro sin reloj
Usa EJEMPLOS_EVAL de control.py + casos reales
python test_rapido.py              # contra producción
python test_rapido.py --local      # contra localhost:8000
"""
import sys, requests, json
import control

BASE = "https://gabriel-production-70c43aa7.up.railway.app"
if "--local" in sys.argv:
    BASE = "http://localhost:8000"

def ask(texto, sid="test-rapido"):
    r = requests.post(f"{BASE}/ask", json={"texto": texto, "sesion_id": sid}, timeout=15)
    return r.json()

# casos de control.py + extras tuyos
CASOS = [
    ("hoy fue un día más o menos pues", lambda d: d["respuesta"]=="Ok, guardado.", "guard no ofrece ayuda"),
    ("agenda reunión mañana pues", lambda d: d["tool_usada"]=="agendar", "tool agendar"),
    ("prender luz cocina pues", lambda d: "Luz" in d["respuesta"] and d["tool_usada"]=="prender_luz", "luz"),
    ("cuenta un chiste pues", lambda d: d["respuesta"]!="Ok, guardado." and len(d["respuesta"].split())<=22, "chiste generativo"),
    ("a cuánto está el real a dolar hoy? Me conviene cambiar? pues", lambda d: d["tool_usada"]=="buscar_web" and d["datos_tool"].get("es_consejo")==True and "historico" in d["datos_tool"], "real con es_consejo+historico vs"),
    ("cómo le fue hoy a palmeiras? pues", lambda d: d["tool_usada"]=="buscar_web", "palmeiras buscar_web"),
]

ok=0
for texto, check, nombre in CASOS:
    try:
        d = ask(texto, sid=f"test-{nombre[:10]}")
        pasa = check(d)
        status = "✓ PASS" if pasa else "✗ FAIL"
        print(f"{status} {nombre}: '{texto}' -> {d['respuesta'][:60]} | tool={d['tool_usada']} | es_consejo={d['datos_tool'].get('es_consejo')} | hist={len(d['datos_tool'].get('historico',[]))}")
        if pasa: ok+=1
        else:
            print(f"  FULL: {json.dumps(d, ensure_ascii=False)[:400]}")
    except Exception as e:
        print(f"✗ ERROR {nombre}: {e}")

print(f"\n{ok}/{len(CASOS)} tests pasaron")
# valida control.py EJEMPLOS_EVAL también
print("\nEJEMPLOS_EVAL en control.py:", control.EJEMPLOS_EVAL)
sys.exit(0 if ok==len(CASOS) else 1)
