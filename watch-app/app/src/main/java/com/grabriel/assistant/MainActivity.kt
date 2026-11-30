package com.grabriel.assistant

import android.app.Activity
import android.content.Intent
import android.graphics.Color
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Si viene de ASSIST (long-press), ir directo a escuchar sin mostrar botón
        if (intent?.action == "android.intent.action.ASSIST") {
            startActivity(Intent(this, AssistantSessionActivity::class.java))
            finish()
            return
        }
        // Arrancar oreja ey gabriel al abrir la app
        try { startForegroundService(Intent(this, HotwordService::class.java)) } catch (_: Exception) {}
        try { startService(Intent(this, HotwordService::class.java)) } catch (_: Exception) {}

        val gradiente = GradientDrawable(
            GradientDrawable.Orientation.TL_BR,
            intArrayOf(
                Color.parseColor("#0F0C29"),
                Color.parseColor("#302B63"),
                Color.parseColor("#24243E")
            )
        )
        gradiente.cornerRadius = 0f

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            background = gradiente
            setPadding(24, 24, 24, 24)
        }

        val saludo = TextView(this).apply {
            text = "Hola Tomás"
            textSize = 26f
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER
            setShadowLayer(12f, 0f, 2f, Color.parseColor("#66000000"))
            letterSpacing = 0.02f
        }

        val subtitulo = TextView(this).apply {
            text = "¿En qué te ayudo?"
            textSize = 13f
            setTextColor(Color.parseColor("#D0D0E8"))
            gravity = Gravity.CENTER
            setPadding(0, 6, 0, 18)
        }

        // puntito pulsante decorativo
        val punto = TextView(this).apply {
            text = "●  escuchando \"ey gabriel\""
            textSize = 9f
            setTextColor(Color.parseColor("#7FD8FF"))
            gravity = Gravity.CENTER
            alpha = 0.9f
            setPadding(0, 0, 0, 18)
        }

        val botonFondo = GradientDrawable().apply {
            shape = GradientDrawable.RECTANGLE
            cornerRadius = 48f
            colors = intArrayOf(Color.parseColor("#7F5AF0"), Color.parseColor("#2CB4FF"))
            orientation = GradientDrawable.Orientation.LEFT_RIGHT
        }

        val boton = Button(this).apply {
            text = "Hablar"
            textSize = 15f
            setTextColor(Color.WHITE)
            background = botonFondo
            stateListAnimator = null
            setPadding(48, 18, 48, 18)
            letterSpacing = 0.06f
            setOnClickListener {
                startActivity(Intent(this@MainActivity, AssistantSessionActivity::class.java))
            }
        }

        val botonSesiones = Button(this).apply {
            text = "Chats"
            textSize = 11f
            setTextColor(Color.parseColor("#D0D0E8"))
            background = GradientDrawable().apply {
                shape = GradientDrawable.RECTANGLE
                cornerRadius = 32f
                setColor(Color.parseColor("#2A2345"))
                setStroke(2, Color.parseColor("#444466"))
            }
            setPadding(32, 12, 32, 12)
            val lp = LinearLayout.LayoutParams(LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT)
            lp.setMargins(0, 12, 0, 0)
            layoutParams = lp
            setOnClickListener {
                startActivity(Intent(this@MainActivity, SessionsMenuActivity::class.java))
            }
        }

        // contenedor centrado para reloj redondo
        val centro = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(16, 0, 16, 0)
            addView(saludo)
            addView(subtitulo)
            addView(punto)
            addView(boton)
            addView(botonSesiones)
        }

        root.addView(centro)
        setContentView(root)
    }
}
