package com.grabriel.assistant

import android.app.Activity
import android.content.Intent
import android.graphics.Color
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import org.json.JSONObject

class SessionsMenuActivity : Activity() {
    private val backendBase = "https://gabriel-production-70c43aa7.up.railway.app"

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val gradiente = GradientDrawable(
            GradientDrawable.Orientation.TL_BR,
            intArrayOf(Color.parseColor("#0F0C29"), Color.parseColor("#302B63"), Color.parseColor("#24243E"))
        )

        val titulo = TextView(this).apply {
            text = "Tus chats"
            textSize = 18f
            setTextColor(Color.WHITE)
            gravity = Gravity.CENTER
            setPadding(0, 16, 0, 8)
        }

        val subtitulo = TextView(this).apply {
            text = "Cargando..."
            textSize = 11f
            setTextColor(Color.parseColor("#D0D0E8"))
            gravity = Gravity.CENTER
            setPadding(0, 0, 0, 12)
        }

        val lista = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(12, 8, 12, 8)
        }

        val scroll = ScrollView(this).apply {
            addView(lista)
        }

        val nuevaBtn = Button(this).apply {
            text = "+ Nueva sesión (otra cosa)"
            textSize = 12f
            setTextColor(Color.WHITE)
            background = GradientDrawable().apply {
                shape = GradientDrawable.RECTANGLE
                cornerRadius = 32f
                colors = intArrayOf(Color.parseColor("#7F5AF0"), Color.parseColor("#2CB4FF"))
                orientation = GradientDrawable.Orientation.LEFT_RIGHT
            }
            setPadding(24, 14, 24, 14)
            setOnClickListener {
                crearNuevaSesion(subtitulo, lista)
            }
        }

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            background = gradiente
            setPadding(16, 16, 16, 16)
            addView(titulo)
            addView(subtitulo)
            addView(nuevaBtn)
            addView(scroll)
        }

        setContentView(root)
        cargarSesiones(subtitulo, lista)
    }

    private fun cargarSesiones(sub: TextView, lista: LinearLayout) {
        Thread {
            try {
                val url = java.net.URL("$backendBase/sesiones")
                val conn = url.openConnection() as java.net.HttpURLConnection
                conn.requestMethod = "GET"
                conn.connectTimeout = 6000
                conn.readTimeout = 6000
                val code = conn.responseCode
                val res = (if (code in 200..299) conn.inputStream else conn.errorStream).bufferedReader().readText()
                val json = JSONObject(res)
                val actual = json.optString("actual", "")
                val sesiones = json.optJSONObject("sesiones") ?: JSONObject()
                Handler(Looper.getMainLooper()).post {
                    sub.text = "Actual: $actual • ${sesiones.length()} chats"
                    lista.removeAllViews()
                    if (sesiones.length() == 0) {
                        lista.addView(TextView(this).apply {
                            text = "No hay chats aún"
                            setTextColor(Color.parseColor("#AAAAAA"))
                            gravity = Gravity.CENTER
                            setPadding(0, 12, 0, 12)
                        })
                    }
                    val keys = sesiones.keys()
                    while (keys.hasNext()) {
                        val sid = keys.next() as String
                        val obj = sesiones.optJSONObject(sid) ?: continue
                        val total = obj.optInt("total", 0)
                        val msgs = obj.optJSONArray("mensajes")
                        val preview = if (msgs != null && msgs.length() > 0) {
                            val last = msgs.optJSONObject(msgs.length() - 1)
                            last?.optString("texto", "")?.take(32) ?: ""
                        } else ""
                        val isActual = sid == actual
                        val btn = Button(this).apply {
                            text = "${if (isActual) "● " else ""}$sid\n$total msgs • $preview"
                            textSize = 10f
                            setTextColor(Color.WHITE)
                            gravity = Gravity.START
                            background = GradientDrawable().apply {
                                shape = GradientDrawable.RECTANGLE
                                cornerRadius = 24f
                                setColor(if (isActual) Color.parseColor("#3A2B6A") else Color.parseColor("#2A2345"))
                                setStroke(2, if (isActual) Color.parseColor("#7F5AF0") else Color.parseColor("#444466"))
                            }
                            setPadding(16, 12, 16, 12)
                            val lp = LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT)
                            lp.setMargins(0, 6, 0, 6)
                            layoutParams = lp
                            setOnClickListener {
                                seleccionarSesion(sid)
                            }
                        }
                        lista.addView(btn)
                    }
                }
            } catch (e: Exception) {
                Handler(Looper.getMainLooper()).post {
                    sub.text = "Error cargando: ${e.message}"
                }
            }
        }.start()
    }

    private fun crearNuevaSesion(sub: TextView, lista: LinearLayout) {
        sub.text = "Creando..."
        Thread {
            try {
                val url = java.net.URL("$backendBase/sesion/nueva")
                val conn = url.openConnection() as java.net.HttpURLConnection
                conn.requestMethod = "POST"
                conn.doOutput = true
                conn.connectTimeout = 6000
                conn.readTimeout = 6000
                conn.outputStream.write("".toByteArray())
                val res = conn.inputStream.bufferedReader().readText()
                val sid = JSONObject(res).optString("sesion_id", "")
                Handler(Looper.getMainLooper()).post {
                    sub.text = "Nueva: $sid"
                    // Abrir directamente AssistantSessionActivity con esa sesión
                    val intent = Intent(this, AssistantSessionActivity::class.java).apply {
                        putExtra("sesion_id", sid)
                    }
                    startActivity(intent)
                    finish()
                }
            } catch (e: Exception) {
                Handler(Looper.getMainLooper()).post { sub.text = "Error: ${e.message}" }
            }
        }.start()
    }

    private fun seleccionarSesion(sid: String) {
        Thread {
            try {
                val url = java.net.URL("$backendBase/sesion/seleccionar")
                val conn = url.openConnection() as java.net.HttpURLConnection
                conn.requestMethod = "POST"
                conn.setRequestProperty("Content-Type", "application/x-www-form-urlencoded")
                conn.doOutput = true
                conn.connectTimeout = 6000
                conn.readTimeout = 6000
                val body = "sesion_id=${java.net.URLEncoder.encode(sid, "UTF-8")}"
                conn.outputStream.write(body.toByteArray())
                conn.inputStream.bufferedReader().readText()
                Handler(Looper.getMainLooper()).post {
                    val intent = Intent(this, AssistantSessionActivity::class.java).apply {
                        putExtra("sesion_id", sid)
                    }
                    startActivity(intent)
                    finish()
                }
            } catch (e: Exception) {
                Handler(Looper.getMainLooper()).post {
                    // Igual abrir, el backend usará actual
                    startActivity(Intent(this, AssistantSessionActivity::class.java).apply { putExtra("sesion_id", sid) })
                    finish()
                }
            }
        }.start()
    }
}
