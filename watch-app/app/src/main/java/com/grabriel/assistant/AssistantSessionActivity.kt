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
import android.view.Gravity
import android.widget.LinearLayout
import android.widget.TextView
import java.util.Locale

/**
 * CAVERNICOLA: Pantalla cuando despierta.
 * 1. Escuchar orden después de "ey gabriel"
 * 2. Mandar a cerebro
 * 3. Hablar respuesta
 * Ahora con gradiente bonito "Hola Tomás"
 */
class AssistantSessionActivity : Activity(), TextToSpeech.OnInitListener {

    private var tts: TextToSpeech? = null
    private var textoTitulo: TextView? = null
    private var textoEstado: TextView? = null
    private var punto: TextView? = null
    private val backendUrl = "https://gabriel-production-70c43aa7.up.railway.app/ask"

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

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
            text = "Yo escuchar... di tu orden"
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

        // Esperar 300ms y empezar a grabar orden
        textoEstado?.postDelayed({ escucharOrden() }, 300)
    }

    private fun escucharOrden() {
        textoEstado?.text = "Escuchando..."
        punto?.setTextColor(Color.parseColor("#00FFB8"))
        val recognizer = SpeechRecognizer.createSpeechRecognizer(this)
        recognizer.setRecognitionListener(object : android.speech.RecognitionListener {
            override fun onResults(results: Bundle?) {
                val texto = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
                textoTitulo?.text = "Tú dijiste"
                textoEstado?.text = "\"$texto\"\nYo pensando..."
                punto?.text = "◐"
                mandarACerebro(texto)
            }
            override fun onError(error: Int) {
                textoTitulo?.text = "Hola Tomás"
                textoEstado?.text = "No escuchar. Intenta de nuevo."
                punto?.text = "●"
                punto?.setTextColor(Color.parseColor("#FF6B6B"))
                finishDelayed()
            }
            override fun onReadyForSpeech(p: Bundle?) {}
            override fun onBeginningOfSpeech() { textoEstado?.text = "Escuchando..." }
            override fun onRmsChanged(v: Float) {}
            override fun onBufferReceived(b: ByteArray?) {}
            override fun onEndOfSpeech() { textoEstado?.text = "Procesando..." }
            override fun onEvent(t: Int, p: Bundle?) {}
            override fun onPartialResults(p: Bundle?) {}
        })
        val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
            putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            putExtra(RecognizerIntent.EXTRA_LANGUAGE, "es-CL")
            putExtra(RecognizerIntent.EXTRA_PROMPT, "Di tu orden")
        }
        recognizer.startListening(intent)
    }

    private fun mandarACerebro(texto: String) {
        Thread {
            try {
                val url = java.net.URL(backendUrl)
                val conn = url.openConnection() as java.net.HttpURLConnection
                conn.requestMethod = "POST"
                conn.setRequestProperty("Content-Type", "application/json")
                conn.doOutput = true
                val body = """{"texto":"$texto"}"""
                conn.outputStream.write(body.toByteArray())
                val res = conn.inputStream.bufferedReader().readText()
                val respuesta = Regex("\"respuesta\"\\s*:\\s*\"([^\"]+)\"").find(res)?.groupValues?.get(1) ?: "Listo"
                Handler(Looper.getMainLooper()).post {
                    textoTitulo?.text = "Grabriel"
                    textoEstado?.text = respuesta
                    punto?.text = "✓"
                    punto?.setTextColor(Color.parseColor("#00FFB8"))
                    tts?.speak(respuesta, TextToSpeech.QUEUE_FLUSH, null, null)
                    finishDelayed(3500)
                }
            } catch(e: Exception) {
                Handler(Looper.getMainLooper()).post {
                    textoTitulo?.text = "Error"
                    textoEstado?.text = "Error cerebro: ${e.message}"
                    punto?.setTextColor(Color.parseColor("#FF6B6B"))
                    finishDelayed(3000)
                }
            }
        }.start()
    }

    private fun finishDelayed(ms: Long = 2000) {
        textoEstado?.postDelayed({ finish() }, ms)
    }

    override fun onInit(status: Int) {
        if (status == TextToSpeech.SUCCESS) tts?.language = Locale("es", "CL")
    }
    override fun onDestroy() { tts?.shutdown(); super.onDestroy() }
}
