# NUBE - Sin reventar PC

## Cerebro en la nube (2 minutos)

1. Crear repo en GitHub y subir carpeta `mvp-grabriel`
```bash
cd /Users/yo/mvp-grabriel
git init
git add .
git commit -m "mvp grabriel"
gh repo create grabriel-mvp --public --source=. --push
```

2. Ir a https://render.com -> New Web Service -> Conectar repo `grabriel-mvp`
- Root Directory: `backend`
- Render detecta Dockerfile solo
- Deploy -> te da URL: `https://grabriel-cerebro.onrender.com`

3. Probar:
```
curl https://grabriel-cerebro.onrender.com/ask -H "Content-Type: application/json" -d '{"texto":"ey gabriel prende luz cocina"}'
```

4. Cambiar en reloj: `AssistantSessionActivity.kt` línea `backendUrl` -> poner tu URL de Render

Listo. PC apagado, reloj funciona en calle.

## App reloj en la nube (sin Android Studio)

1. Al hacer push a GitHub, Actions compila APK automático
2. Ir a GitHub -> Actions -> descargar `grabriel-watch-apk`
3. Instalar:
```
adb connect IP_RELOJ:5555
adb install grabriel-watch.apk
```

## Alternativas gratis

- Railway.app (más rápido que Render)
- Fly.io: `fly launch` en carpeta backend
- Si quieres aún más simple: usa `ngrok http 8000` para probar 5 min sin deploy

## Costo

Todo gratis para MVP. Render free se duerme a los 15 min sin uso, despierta en 30 seg al decir ey gabriel.
Si molesta, usar Railway o Fly que no se duermen.
