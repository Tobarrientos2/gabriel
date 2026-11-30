package com.grabriel.assistant

import android.app.*
import android.content.Intent
import android.os.IBinder
import android.speech.SpeechRecognizer
import android.speech.RecognitionListener
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.Bundle

/**
 * CAVERNICOLA: Oreja siempre abierta.
 * MVP usa SpeechRecognizer simple. V2 usa Porcupine para "ey gabriel" offline.
 * 
 * Flujo MVP precario:
 * 1. Servicio foreground siempre vivo
 * 2. Escuchar en loop con SpeechRecognizer
 * 3. Si escuchar "ey gabriel" -> vibrar y abrir AssistantSessionActivity
 */
class HotwordService : Service() {

    private var speechRecognizer: SpeechRecognizer? = null
    private var escuchando = false

    override fun onCreate() {
        super.onCreate()
        crearNotificacion()
        empezarEscuchar()
    }

    private fun crearNotificacion() {
        val channelId = "grabriel_oreja"
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(channelId, "Grabriel escucha", NotificationManager.IMPORTANCE_LOW)
            getSystemService(NotificationManager::class.java).createNotificationChannel(channel)
        }
        val notif = Notification.Builder(this, channelId)
            .setContentTitle("Grabriel escuchando...")
            .setContentText("Di: ey gabriel")
            .setSmallIcon(android.R.drawable.ic_btn_speak_now)
            .build()
        
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(1, notif, ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE)
        } else {
            startForeground(1, notif)
        }
    }

    private fun empezarEscuchar() {
        // NOTA MVP: Para "ey gabriel" real, aquí va Porcupine:
        // porcupine = Porcupine.Builder().setKeywordPath("ey-gabriel.ppn").build()
        // porcupine.start { if(detected) despertar() }
        
        // MVP precario: loop de SpeechRecognizer buscando texto "ey gabriel"
        // Gasta más batería pero valida e2e en 1 hora sin Porcupine
        speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this)
        speechRecognizer?.setRecognitionListener(object : RecognitionListener {
            override fun onResults(results: Bundle?) {
                val texto = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull() ?: ""
                if (texto.lowercase().contains("gabriel") || texto.lowercase().contains("ey")) {
                    despertar(texto)
                }
                // Seguir escuchando
                if (escuchando) reiniciarEscucha()
            }
            override fun onError(error: Int) { if (escuchando) reiniciarEscucha() }
            override fun onReadyForSpeech(p: Bundle?) {}
            override fun onBeginningOfSpeech() {}
            override fun onRmsChanged(v: Float) {}
            override fun onBufferReceived(b: ByteArray?) {}
            override fun onEndOfSpeech() {}
            override fun onEvent(t: Int, p: Bundle?) {}
            override fun onPartialResults(p: Bundle?) {}
        })
        escuchando = true
        reiniciarEscucha()
    }

    private fun reiniciarEscucha() {
        try {
            val intent = android.content.Intent(android.speech.RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE_MODEL, android.speech.RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE, "es-CL")
            }
            speechRecognizer?.startListening(intent)
        } catch(e: Exception) {}
    }

    private fun despertar(textoDetectado: String) {
        // Vibrar y abrir pantalla
        val vib = getSystemService(VIBRATOR_SERVICE) as android.os.Vibrator
        vib.vibrate(android.os.VibrationEffect.createOneShot(200, 255))
        
        val intent = Intent(this, AssistantSessionActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            putExtra("hotword", textoDetectado)
        }
        startActivity(intent)
    }

    override fun onBind(intent: Intent?): IBinder? = null
    override fun onDestroy() {
        escuchando = false
        speechRecognizer?.destroy()
        super.onDestroy()
    }
}
