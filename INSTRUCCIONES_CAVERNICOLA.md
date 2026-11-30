# MVP GRABRIEL - Instrucciones cavernícola

## Yo qué tener ahora

```
mvp-grabriel/
  backend/main.py  -> cerebro con tools
  watch-app/       -> app reloj que escucha ey gabriel
```

## Paso 1: Probar cerebro sin reloj (2 minutos)

```bash
cd /Users/yo/mvp-grabriel/backend
pip install -r requirements.txt
python main.py
# En otra terminal:
curl -X POST http://localhost:8000/ask -H 'Content-Type: application/json' -d '{"texto":"ey gabriel prende luz cocina"}'
# Debe responder: Luz de cocina prendida
```

Si esto funciona, cerebro vivo.

## Paso 2: Poner app en reloj Ultra 2

### Opción rápida (sin compilar, para probar hoy):
Usar ADB por WiFi:

1. Reloj: Ajustes > Acerca de > tocar 7 veces "Versión" -> activar modo desarrollador
2. Reloj: Ajustes > Opciones desarrollador > Depuración ADB + Depuración por WiFi -> ver IP (ej 192.168.1.50:5555)
3. En tu Mac:
```bash
adb connect 192.168.1.50:5555
adb install tu-app.apk
```

### Para compilar MVP real:
1. Abrir Android Studio > New Project > Wear OS > Empty Activity
2. Copiar 3 archivos .kt y AndroidManifest.xml que yo hice
3. Cambiar en AssistantSessionActivity.kt la IP `192.168.1.100` por IP de tu Mac
4. Build > Generate APK > instalar con adb

## Paso 3: Hacer que sea asistente por defecto

Reloj: Ajustes > Apps > Apps predeterminadas > App de asistente > elegir "Grabriel"

Ahora:
- Mantener botón lateral -> abre Grabriel (no Gemini)
- Decir "ey gabriel" -> oreja despierta (si servicio vivo)

## Paso 4: Conectar Gemini a tus tools (si quieres híbrido)

Tu backend ya tiene `/mcp/call` y `/tools`

Dile a Gemini:
```
Tengo tools en http://tu-ip:8000/tools
Llámalas via POST http://tu-ip:8000/mcp/call
```

O usa Vertex AI Extensions con OpenAPI.

## Qué hacer luego (después de probar e2e)

1. Cambiar Porcupine por SpeechRecognizer (ahorra batería 10x)
2. Cambiar cerebro de lógica cavernícola a GPT-4o / Gemini con function calling real
3. Conectar tus tools reales en main.py línea 35

## Dudas cavernícola

- ¿No escucha ey gabriel con pantalla apagada? Normal en MVP. Prueba con pantalla prendida primero.
- ¿Error de IP? Mac y reloj deben estar en mismo WiFi
- ¿Quieres que yo compile APK por ti? Dime IP de tu Mac y lo hago.

---
Yo listo. Tú probar cerebro primero.
