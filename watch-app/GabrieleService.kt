package com.grabriel.assistant

import android.service.voice.VoiceInteractionService
import android.service.voice.VoiceInteractionSession
import android.content.Intent
import android.os.Bundle

/**
 * CAVERNICOLA: Yo ser asistente.
 * Sistema llamar a este servicio cuando usuario decir "ey google" o mantener botón.
 * Ahora sistema llamar a mi en vez de Gemini.
 */
class GabrieleService : VoiceInteractionService() {
    override fun onReady() {
        super.onReady()
        // Yo listo
    }

    override fun onNewSession(bundle: Bundle?): VoiceInteractionSession {
        return GrabrielSession(this)
    }
}

class GrabrielSession(private val service: VoiceInteractionService) : VoiceInteractionSession(service) {
    override fun onShow(args: Bundle?, flags: Int) {
        super.onShow(args, flags)
        // Abrir pantalla que escucha
        val intent = Intent(context, AssistantSessionActivity::class.java)
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        context.startActivity(intent)
    }
}
