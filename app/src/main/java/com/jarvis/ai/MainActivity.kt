package com.jarvis.ai

import android.Manifest
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Bundle
import android.speech.RecognitionListener
import android.speech.RecognizerIntent
import android.speech.SpeechRecognizer
import android.speech.tts.TextToSpeech
import android.text.InputType
import android.view.Gravity
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.Locale

class MainActivity : Activity() {

    private lateinit var statusText: TextView
    private lateinit var apiKeyInput: EditText
    private lateinit var tts: TextToSpeech
    private lateinit var speechRecognizer: SpeechRecognizer

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), 1)
        }

        val prefs = getSharedPreferences("JarvisPrefs", Context.MODE_PRIVATE)
        val savedKey = prefs.getString("groq_api_key", "") ?: ""

        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(50, 50, 50, 50)
            setBackgroundColor(0xFF0A0F1C.toInt())
        }

        // API Key Input Box
        apiKeyInput = EditText(this).apply {
            hint = "Yahan Groq API Key paste karein (gsk_...)"
            setText(savedKey)
            setTextColor(0xFFFFFFFF.toInt())
            setHintTextColor(0xFF8899AA.toInt())
            setBackgroundColor(0xFF16213E.toInt())
            setPadding(30, 30, 30, 30)
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
        }

        val saveKeyBtn = Button(this).apply {
            text = "💾 API Key Save Karein"
            textSize = 15f
            setBackgroundColor(0xFF1F4068.toInt())
            setTextColor(0xFFFFFFFF.toInt())
        }

        statusText = TextView(this).apply {
            text = if (savedKey.isEmpty()) "Pehle upar Groq API Key save karein!" else "JARVIS Online Hai!\nNeeche button dabayein aur bolein"
            textSize = 20f
            setTextColor(0xFFFFFFFF.toInt())
            gravity = Gravity.CENTER
            setPadding(0, 70, 0, 70)
        }

        val talkBtn = Button(this).apply {
            text = "🎙️ JARVIS Se Baat Karein"
            textSize = 20f
            setBackgroundColor(0xFF00A8E8.toInt())
            setTextColor(0xFFFFFFFF.toInt())
            setPadding(40, 40, 40, 40)
        }

        layout.addView(apiKeyInput)
        layout.addView(saveKeyBtn)
        layout.addView(statusText)
        layout.addView(talkBtn)
        setContentView(layout)

        saveKeyBtn.setOnClickListener {
            val key = apiKeyInput.text.toString().trim()
            if (key.isNotEmpty()) {
                prefs.edit().putString("groq_api_key", key).apply()
                Toast.makeText(this, "API Key Save Ho Gayi!", Toast.LENGTH_SHORT).show()
                statusText.text = "JARVIS Tayyar Hai!\nAb button daba kar baat karein"
            } else {
                Toast.makeText(this, "Pehle valid API Key likhein", Toast.LENGTH_SHORT).show()
            }
        }

        tts = TextToSpeech(this) { status ->
            if (status == TextToSpeech.SUCCESS) {
                tts.language = Locale("ur", "PK")
            }
        }

        speechRecognizer = SpeechRecognizer.createSpeechRecognizer(this)
        speechRecognizer.setRecognitionListener(object : RecognitionListener {
            override fun onResults(results: Bundle?) {
                val spoken = results?.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)?.firstOrNull()
                if (!spoken.isNullOrEmpty()) {
                    statusText.text = "Aap: $spoken\nJARVIS soch raha hai..."
                    askJarvis(spoken)
                } else {
                    statusText.text = "Awaaz clear nahi thi, dobara bolein."
                }
            }
            override fun onError(error: Int) { statusText.text = "Dobara button dabayein aur bolein." }
            override fun onReadyForSpeech(params: Bundle?) {}
            override fun onBeginningOfSpeech() {}
            override fun onRmsChanged(rmsdB: Float) {}
            override fun onBufferReceived(buffer: ByteArray?) {}
            override fun onEndOfSpeech() {}
            override fun onPartialResults(partialResults: Bundle?) {}
            override fun onEvent(eventType: Int, params: Bundle?) {}
        })

        talkBtn.setOnClickListener {
            val currentKey = prefs.getString("groq_api_key", "") ?: ""
            if (currentKey.isEmpty()) {
                Toast.makeText(this, "Pehle upar API Key save karein!", Toast.LENGTH_SHORT).show()
                return@setOnClickListener
            }
            statusText.text = "Sun raha hoon... Bolein!"
            val intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH).apply {
                putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                putExtra(RecognizerIntent.EXTRA_LANGUAGE, "ur-PK")
            }
            speechRecognizer.startListening(intent)
        }
    }

    private fun askJarvis(prompt: String) {
        val prefs = getSharedPreferences("JarvisPrefs", Context.MODE_PRIVATE)
        val apiKey = prefs.getString("groq_api_key", "") ?: ""

        Thread {
            try {
                val url = URL("https://groq.com")
                val conn = (url.openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"
                    setRequestProperty("Authorization", "Bearer $apiKey")
                    setRequestProperty("Content-Type", "application/json")
                    doOutput = true
                }

                val sysPrompt = """
                    Tum JARVIS ho, user ke Android phone ke assistant. Roman Urdu mein mukhtasar jawab do.
                    Agar user koi app ya settings kholne ko kahe toh sirf JSON do:
                    {"reply": "Ji sir, khol raha hoon", "action": "open_app", "target": "app ka naam english mein"}
                    Agar aam baat ho toh:
                    {"reply": "Tumhara jawab", "action": "chat", "target": ""}
                    Sirf valid JSON return karo.
                """.trimIndent()

                val body = JSONObject().apply {
                    put("model", "llama-3.3-70b-versatile")
                    put("messages", JSONArray().apply {
                        put(JSONObject().put("role", "system").put("content", sysPrompt))
                        put(JSONObject().put("role", "user").put("content", prompt))
                    })
                }

                conn.outputStream.use { it.write(body.toString().toByteArray()) }
                val response = conn.inputStream.bufferedReader().readText()
                val rawContent = JSONObject(response)
                    .getJSONArray("choices").getJSONObject(0)
                    .getJSONObject("message").getString("content")
                    .replace("```json", "").replace("```", "").trim()

                val parsed = JSONObject(rawContent)
                val reply = parsed.optString("reply", "Ji sir")
                val action = parsed.optString("action", "chat")
                val target = parsed.optString("target", "")

                runOnUiThread {
                    statusText.text = "JARVIS: $reply"
                    tts.speak(reply, TextToSpeech.QUEUE_FLUSH, null, "jarvis")
                    if (action == "open_app" && target.isNotEmpty()) {
                        openAnyApp(target)
                    }
                }
            } catch (e: Exception) {
                runOnUiThread { statusText.text = "Internet ya API Key check karein." }
            }
        }.start()
    }

    private fun openAnyApp(appName: String) {
        val query = appName.lowercase().trim()
        if (query.contains("setting")) {
            startActivity(Intent("android.settings.SETTINGS"))
            return
        }
        val pm = packageManager
        val apps = pm.getInstalledApplications(0)
        for (app in apps) {
            val label = pm.getApplicationLabel(app).toString().lowercase()
            val pkg = app.packageName.lowercase()
            if (label.contains(query) || pkg.contains(query)) {
                val launch = pm.getLaunchIntentForPackage(app.packageName)
                if (launch != null) {
                    startActivity(launch)
                    return
                }
            }
        }
        statusText.text = "JARVIS: '$appName' phone mein nahi mila."
    }
}
