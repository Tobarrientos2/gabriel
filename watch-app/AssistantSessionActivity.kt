package com.grabriel.assistant

import android.app.Activity
import android.os.Bundle
import android.speech.SpeechRecognizer
import android.speech.RecognizerIntent
import android.speech.tts.TextToSpeech
import android.widget.TextView
import android.content.Intent
import java.util.Locale
import kotlinx.coroutines.*

/**
 * CAVERNICOLA: Pantalla cuando despierta.
 * 1. Escuchar orden después de "ey gabriel"
 * 2. Mandar a cerebro
 * 3. Hablar respuesta
 */
class AssistantSessionActivity : Activity(), TextToSpeech.OnInitListener {

    private var tts: TextToSpeech? = null
    private var textoVista: TextView? = null
    private val backendUrl = "http://192.168.1.100:8000/ask" // CAMBIAR A TU IP

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        textoVista = TextView(this).apply {
            text = "Yo escuchar... di tu orden"
            textSize = 18f
            setPadding(20,40,20,20)
        }
        setContentView(textoVista)
        tts = TextToSpeech(this, this)
        
        // Esperar 300ms y empezar a grabar orden
        textoVista?.postDelayed({ escucharOrden() }, 300)
    }

    private fun escucharOrden() {
        val recognizer = SpeechRecognizer.createSpeechRecognizer(this)
        recognizer.setRecognitionListener(object : android.speech.RecognitionListener {
            override fun onResults(results: Bundle?) {
                val texto = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
                textoVista?.text = "Tú: $texto\nYo pensando..."
                mandarACerebro(texto)
            }
            override fun onError(error: Int) { textoVista?.text = "No escuchar. Intenta de nuevo."; finishDelayed() }
            override fun onReadyForSpeech(p: Bundle?) {}
            override fun onBeginningOfSpeech() { textoVista?.text = "Escuchando..." }
            override fun onRmsChanged(v: Float) {}
            override fun onBufferReceived(b: ByteArray?) {}
            override fun onEndOfSpeech() {}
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
        // MVP: llamada HTTP simple sin librerías
        CoroutineScope(Dispatchers.IO).launch {
            try {
                val url = java.net.URL(backendUrl)
                val conn = url.openConnection() as java.net.HttpURLConnection
                conn.requestMethod = "POST"
                conn.setRequestProperty("Content-Type", "application/json")
                conn.doOutput = true
                val body = """{"texto":"$texto"}"""
                conn.outputStream.write(body.toByteArray())
                val res = conn.inputStream.bufferedReader().readText()
                // Parse simple: buscar "respuesta"
                val respuesta = Regex("\"respuesta\"\\s*:\\s*\"([^\"]+)\"").find(res)?.groupValues?.get(1) ?: "Listo"
                withContext(Dispatchers.Main) {
                    textoVista?.text = "Tu: $texto\nYo: $respuesta"
                    tts?.speak(respuesta, TextToSpeech.QUEUE_FLUSH, null, null)
                    finishDelayed(3000)
                }
            } catch(e: Exception) {
                withContext(Dispatchers.Main) {
                    textoVista?.text = "Error cerebro: ${e.message}\nRevisa IP: $backendUrl"
                    finishDelayed(3000)
                }
            }
        }
    }

    private fun finishDelayed(ms: Long = 2000) {
        textoVista?.postDelayed({ finish() }, ms)
    }

    override fun onInit(status: Int) {
        if (status == TextToSpeech.SUCCESS) tts?.language = Locale("es", "CL")
    }
    override fun onDestroy() { tts?.shutdown(); super.onDestroy() }
}
