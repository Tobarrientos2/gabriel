package com.grabriel.assistant

import android.app.Activity
import android.content.Intent
import android.graphics.Color
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.util.Log
import android.view.Gravity
import android.widget.LinearLayout
import android.widget.TextView
import java.util.Locale
import org.json.JSONObject

/**
 * CAVERNICOLA: Pantalla cuando despierta con botón.
 * FIX botón: SpeechRecognizer robusto + limpia "ey gabriel" + muestra error real
 */
class AssistantSessionActivity : Activity(), TextToSpeech.OnInitListener {

    private var tts: TextToSpeech? = null
    private var textoTitulo: TextView? = null
    private var textoEstado: TextView? = null
    private var punto: TextView? = null
    private var recognizer: SpeechRecognizer? = null
    private val backendUrl = "https://gabriel-production-70c43aa7.up.railway.app/ask"
    private val TAG = "GrabrielSession"
    private val bufferAcumulado = StringBuilder()
    private var sesionId: String? = null
    private fun esCierrePues(texto: String): Boolean {
        val t = texto.trim().lowercase()
        return t == "pues" || t == "pués" || t.endsWith(" pues") || t.endsWith(" pués")
    }
    private fun quitarPuesFinal(texto: String): String {
        return texto.trim().replace(Regex("\\s+pu[eé]s\\s*$", RegexOption.IGNORE_CASE), "").trim()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        sesionId = intent.getStringExtra("sesion_id")

        val gradiente = GradientDrawable(
            GradientDrawable.Orientation.TL_BR,
            intArrayOf(
                Color.parseColor("#0F0C29"),
                Color.parseColor("#302B63"),
                Color.parseColor("#24243E")
            )
        )

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            background = gradiente
            setPadding(24, 24, 24, 24)
        }

        textoTitulo = TextView(this).apply {
            text = "Hola Tomás"
            textSize = 24f
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER
            setShadowLayer(12f, 0f, 2f, Color.parseColor("#66000000"))
        }

        punto = TextView(this).apply {
            text = "●"
            textSize = 28f
            setTextColor(Color.parseColor("#2CB4FF"))
            gravity = Gravity.CENTER
            setPadding(0, 8, 0, 8)
            alpha = 0.95f
        }

        textoEstado = TextView(this).apply {
            text = "Tocaste Hablar\nYo escuchar..."
            textSize = 13f
            setTextColor(Color.parseColor("#D8D8F0"))
            gravity = Gravity.CENTER
            setPadding(16, 8, 16, 0)
        }

        val centro = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            addView(textoTitulo)
            addView(punto)
            addView(textoEstado)
        }

        root.addView(centro)
        setContentView(root)

        tts = TextToSpeech(this, this)
        textoEstado?.postDelayed({ escucharOrden() }, 400)
    }

    private fun escucharOrden() {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            Log.e(TAG, "SpeechRecognizer no disponible en este reloj")
            textoTitulo?.text = "Error"
            textoEstado?.text = "Voz no disponible en reloj.\nPrueba con Google instalado."
            punto?.text = "✕"
            punto?.setTextColor(Color.parseColor("#FF6B6B"))
            finishDelayed(4000)
            return
        }

        textoEstado?.text = "Escuchando...\nDi: prende luz cocina"
        punto?.setTextColor(Color.parseColor("#00FFB8"))
        punto?.text = "●"

        recognizer?.destroy()
        recognizer = SpeechRecognizer.createSpeechRecognizer(this)
        recognizer?.setRecognitionListener(object : android.speech.RecognitionListener {
            override fun onReadyForSpeech(p: Bundle?) {
                Log.d(TAG, "onReadyForSpeech")
                textoEstado?.text = "Escuchando..."
            }
            override fun onBeginningOfSpeech() {
                Log.d(TAG, "onBeginningOfSpeech")
                textoEstado?.text = "Escuchando..."
                punto?.setTextColor(Color.parseColor("#00FFB8"))
            }
            override fun onResults(results: Bundle?) {
                val texto = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
                Log.d(TAG, "onResults: $texto")
                if (texto.isBlank()) {
                    textoTitulo?.text = "Escuchando..."
                    textoEstado?.text = if (bufferAcumulado.isNotEmpty()) "Acumulado: $bufferAcumulado\nDi más o termina con pues" else "Vacío. Di algo y termina con pues."
                    Handler(Looper.getMainLooper()).postDelayed({ escucharOrden() }, 1000)
                    return
                }
                // Si es solo "pues" y hay acumulado, cerrar acumulado; si no hay acumulado y es solo pues, cerrar sesión
                if (esCierrePues(texto) && bufferAcumulado.isEmpty()) {
                    // Caso: dijo solo "pues" sin nada antes -> cerrar
                    val limpioSolo = quitarPuesFinal(texto).ifEmpty { texto }
                    if (limpioSolo.trim().lowercase() == "pues" || limpioSolo.isEmpty()) {
                        textoTitulo?.text = "Chao"
                        textoEstado?.text = "Pues recibido. Cerrando."
                        punto?.text = "○"
                        try { tts?.speak("Chao", TextToSpeech.QUEUE_FLUSH, null, "grabriel") } catch(_: Exception) {}
                        finishDelayed(1200)
                        return
                    }
                }
                // Limpiar "ey gabriel" si lo dijo
                var limpio = texto.replace(Regex("^(ey|hey|oye|ei)\\s+gabriel[\\s,]*", RegexOption.IGNORE_CASE), "").trim().ifEmpty { texto }

                // Si termina en pues -> es cierre de la suma acumulada
                if (esCierrePues(limpio) || esCierrePues(texto)) {
                    val sinPues = quitarPuesFinal(limpio)
                    if (sinPues.isNotBlank()) {
                        if (bufferAcumulado.isNotEmpty()) bufferAcumulado.append(" ")
                        bufferAcumulado.append(sinPues)
                    }
                    val total = bufferAcumulado.toString().trim()
                    if (total.isEmpty()) {
                        textoTitulo?.text = "Chao"
                        textoEstado?.text = "Pues recibido. Cerrando."
                        punto?.text = "○"
                        try { tts?.speak("Chao", TextToSpeech.QUEUE_FLUSH, null, "grabriel") } catch(_: Exception) {}
                        bufferAcumulado.clear()
                        finishDelayed(1200)
                        return
                    }
                    Log.d(TAG, "Acumulado completo pues: $total")
                    textoTitulo?.text = "Enviando"
                    textoEstado?.text = "\"$total\"\nYo pensando..."
                    punto?.text = "◐"
                    val paraEnviar = total
                    bufferAcumulado.clear()
                    mandarACerebro(paraEnviar, texto)
                    return
                }

                // No termina en pues -> acumular y seguir escuchando sin llamar backend
                if (limpio.isNotBlank()) {
                    if (bufferAcumulado.isNotEmpty()) bufferAcumulado.append(" ")
                    bufferAcumulado.append(limpio)
                }
                textoTitulo?.text = "Acumulando"
                textoEstado?.text = "\"$bufferAcumulado\"\nDi más o termina con pues"
                punto?.text = "●"
                punto?.setTextColor(Color.parseColor("#7FD8FF"))
                // Seguir escuchando para sumar más, sin TTS intermedio
                Handler(Looper.getMainLooper()).postDelayed({ escucharOrden() }, 900)
            }
            override fun onError(error: Int) {
                val msg = when(error) {
                    SpeechRecognizer.ERROR_AUDIO -> "ERROR_AUDIO (1)"
                    SpeechRecognizer.ERROR_CLIENT -> "ERROR_CLIENT (5)"
                    SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS -> "SIN PERMISO MIC (9)"
                    SpeechRecognizer.ERROR_NETWORK -> "ERROR_NETWORK (2)"
                    SpeechRecognizer.ERROR_NETWORK_TIMEOUT -> "TIMEOUT RED (1)"
                    SpeechRecognizer.ERROR_NO_MATCH -> "NO_MATCH (7) - no entendió"
                    SpeechRecognizer.ERROR_RECOGNIZER_BUSY -> "BUSY (8)"
                    SpeechRecognizer.ERROR_SERVER -> "SERVER (4)"
                    SpeechRecognizer.ERROR_SPEECH_TIMEOUT -> "TIMEOUT VOZ (6) - habla más rápido"
                    else -> "ERROR $error"
                }
                Log.e(TAG, "onError: $msg")
                textoTitulo?.text = "Escuchando..."
                textoEstado?.text = "$msg\nDi otro comando o 'pues' para cerrar."
                punto?.text = "●"
                punto?.setTextColor(Color.parseColor("#FF6B6B"))
                // No cerrar, seguir en loop
                Handler(Looper.getMainLooper()).postDelayed({ escucharOrden() }, 1500)
            }
            override fun onRmsChanged(v: Float) {}
            override fun onBufferReceived(b: ByteArray?) {}
            override fun onEndOfSpeech() {
                Log.d(TAG, "onEndOfSpeech")
                textoEstado?.text = "Procesando..."
            }
            override fun onEvent(t: Int, p: Bundle?) {}
            override fun onPartialResults(p: Bundle?) {}
        })

        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, "es-CL")
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, "es-CL")
            putExtra(RecognizerIntent.EXTRA_ONLY_RETURN_LANGUAGE_PREFERENCE, false)
            putExtra(RecognizerIntent.EXTRA_PROMPT, "Di tu orden")
            putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1)
            // Fallback si es-CL no instalado, el sistema usa es
        }
        try {
            recognizer?.startListening(intent)
        } catch(e: Exception) {
            Log.e(TAG, "startListening crash", e)
            textoEstado?.text = "Crash mic: ${e.message}"
            finishDelayed(3000)
        }
    }

    private fun mandarACerebro(textoLimpio: String, textoOriginal: String) {
        Thread {
            try {
                val url = java.net.URL(backendUrl)
                val conn = url.openConnection() as java.net.HttpURLConnection
                conn.requestMethod = "POST"
                conn.setRequestProperty("Content-Type", "application/json")
                conn.connectTimeout = 8000
                conn.readTimeout = 8000
                conn.doOutput = true
                // Usar JSONObject para escapar bien comillas + sesion
                val json = JSONObject().apply {
                    put("texto", textoLimpio)
                    if (sesionId != null) put("sesion_id", sesionId)
                }.toString()
                conn.outputStream.write(json.toByteArray(Charsets.UTF_8))
                val code = conn.responseCode
                val stream = if (code in 200..299) conn.inputStream else conn.errorStream
                val res = stream.bufferedReader().readText()
                Log.d(TAG, "backend $code: $res")
                val respuesta = try {
                    JSONObject(res).optString("respuesta", "Listo")
                } catch(_: Exception) {
                    Regex("\"respuesta\"\\s*:\\s*\"([^\"]+)\"").find(res)?.groupValues?.get(1) ?: "Listo: $res".take(80)
                }
                Handler(Looper.getMainLooper()).post {
                    textoTitulo?.text = "Grabriel"
                    textoEstado?.text = "$respuesta\n\nDi otro comando o 'po' para salir."
                    punto?.text = "✓"
                    punto?.setTextColor(Color.parseColor("#00FFB8"))
                    try { tts?.speak(respuesta, TextToSpeech.QUEUE_FLUSH, null, "grabriel") } catch(_: Exception) {}
                    // Quedarse escuchando el siguiente comando
                    Handler(Looper.getMainLooper()).postDelayed({ escucharOrden() }, 2500)
                }
            } catch(e: Exception) {
                Log.e(TAG, "backend error", e)
                Handler(Looper.getMainLooper()).post {
                    textoTitulo?.text = "Error"
                    textoEstado?.text = "Error cerebro: ${e.message}\n$backendUrl\nDi otro comando o 'po'."
                    punto?.setTextColor(Color.parseColor("#FF6B6B"))
                    Handler(Looper.getMainLooper()).postDelayed({ escucharOrden() }, 2500)
                }
            }
        }.start()
    }

    private fun finishDelayed(ms: Long = 3000) {
        textoEstado?.postDelayed({ try { finish() } catch(_: Exception) {} }, ms)
    }

    override fun onInit(status: Int) {
        if (status == TextToSpeech.SUCCESS) {
            try { tts?.language = Locale("es", "CL") } catch(_: Exception) { tts?.language = Locale("es") }
        }
    }
    override fun onDestroy() {
        try { recognizer?.destroy() } catch(_: Exception) {}
        tts?.shutdown()
        super.onDestroy()
    }
}
