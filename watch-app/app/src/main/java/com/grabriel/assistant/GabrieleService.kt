package com.grabriel.assistant

import android.content.Intent
import android.os.Bundle
import android.service.voice.VoiceInteractionService
import android.service.voice.VoiceInteractionSession
import android.service.voice.VoiceInteractionSessionService
import android.speech.RecognitionService
import android.speech.RecognizerIntent
import android.content.Intent as AndroidIntent

/**
 * 1. VoiceInteractionService vacio - es lo que Android busca para listar la app en Ajustes
 */
class GabrieleService : VoiceInteractionService() {
    override fun onReady() {
        super.onReady()
    }
}

/**
 * 2. VoiceInteractionSessionService - Android lo llama al hacer gesto de asistente
 */
class GrabrielVoiceInteractionSessionService : VoiceInteractionSessionService() {
    override fun onNewSession(args: Bundle?): VoiceInteractionSession {
        return GrabrielSession(this)
    }
}

class GrabrielSession(private val service: VoiceInteractionSessionService) : VoiceInteractionSession(service) {
    override fun onShow(args: Bundle?, flags: Int) {
        super.onShow(args, flags)
        val intent = Intent(context, AssistantSessionActivity::class.java).apply {
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
        context.startActivity(intent)
    }
}

/**
 * 3. RecognitionService dummy - obligatorio aunque no transcribamos, si no la app no aparece en la lista
 */
class GrabrielRecognitionService : RecognitionService() {
    override fun onStartListening(intent: AndroidIntent?, listener: Callback?) {
        // Reportar no disponible sin bloquear
        listener?.error(6) // ERROR_CLIENT
    }
    override fun onCancel(listener: Callback?) {}
    override fun onStopListening(listener: Callback?) {}
}
