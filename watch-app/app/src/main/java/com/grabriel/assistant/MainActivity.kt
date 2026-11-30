package com.grabriel.assistant

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView

class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(20, 20, 20, 20)
        }
        val texto = TextView(this).apply {
            text = "Grabriel - Toca para hablar"
            textSize = 16f
            setPadding(0, 20, 0, 20)
        }
        val boton = Button(this).apply {
            text = "Hablar"
            setOnClickListener {
                startActivity(Intent(this@MainActivity, AssistantSessionActivity::class.java))
            }
        }
        layout.addView(texto)
        layout.addView(boton)
        setContentView(layout)
    }
}
