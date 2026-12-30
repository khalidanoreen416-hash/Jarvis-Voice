import json
import threading
import requests
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.clock import Clock
from kivy.utils import platform

if platform == 'android':
    from jnius import autoclass, PythonJavaClass, java_method
    from android.runnable import run_on_ui_thread
    from android.permissions import request_permissions, Permission

    PythonActivity = autoclass('org.kivy.android.PythonActivity')
    Intent = autoclass('android.content.Intent')
    RecognizerIntent = autoclass('android.speech.RecognizerIntent')
    SpeechRecognizer = autoclass('android.speech.SpeechRecognizer')
    TextToSpeech = autoclass('android.speech.tts.TextToSpeech')
    Locale = autoclass('java.util.Locale')

# Yahan apni Free Groq API Key dalein (https://groq.com se free milti hai)
GROQ_API_KEY = "YAHAN_APNI_GROQ_API_KEY_DALEIN"


class SpeechListener(PythonJavaClass):
    __javainterfaces__ = ['android/speech/RecognitionListener']
    __javacontext__ = 'app'

    def __init__(self, callback):
        super().__init__()
        self.callback = callback

    @java_method('(Landroid/os/Bundle;)V')
    def onResults(self, results):
        matches = results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION)
        if matches and matches.size() > 0:
            self.callback(matches.get(0))

    @java_method('(I)V')
    def onError(self, error):
        self.callback(None)

    @java_method('()V')
    def onReadyForSpeech(self): pass
    @java_method('()V')
    def onBeginningOfSpeech(self): pass
    @java_method('(F)V')
    def onRmsChanged(self, rmsdB): pass
    @java_method('([B)V')
    def onBufferReceived(self, buffer): pass
    @java_method('()V')
    def onEndOfSpeech(self): pass
    @java_method('(Landroid/os/Bundle;)V')
    def onPartialResults(self, partialResults): pass
    @java_method('(ILandroid/os/Bundle;)V')
    def onEvent(self, eventType, params): pass


class JarvisAndroidApp(App):
    def build(self):
        self.tts = None
        if platform == 'android':
            request_permissions([
                Permission.RECORD_AUDIO,
                Permission.INTERNET
            ])
            self._init_tts()

        self.layout = BoxLayout(orientation='vertical', padding=30, spacing=20)

        self.status_label = Label(
            text="JARVIS Online Hai!\nNeeche button dabayein aur hukam dein",
            font_size='20sp',
            halign='center',
            valign='middle'
        )
        self.status_label.bind(size=self.status_label.setter('text_size'))
        self.layout.add_widget(self.status_label)

        self.talk_btn = Button(
            text="🎙️ JARVIS Se Baat Karein",
            font_size='22sp',
            size_hint=(1, 0.25),
            background_color=(0.1, 0.6, 1, 1)
        )
        self.talk_btn.bind(on_press=self.start_listening)
        self.layout.add_widget(self.talk_btn)

        return self.layout

    @run_on_ui_thread
    def _init_tts(self):
        activity = PythonActivity.mActivity
        self.tts = TextToSpeech(activity, None)
        self.tts.setLanguage(Locale("ur", "PK"))

    def update_status(self, text):
        Clock.schedule_once(lambda dt: setattr(self.status_label, 'text', text))

    def start_listening(self, instance):
        self.update_status("Sun raha hoon... Bolein!")
        if platform == 'android':
            self._start_android_stt()

    @run_on_ui_thread
    def _start_android_stt(self):
        activity = PythonActivity.mActivity
        self.recognizer = SpeechRecognizer.createSpeechRecognizer(activity)
        self.listener = SpeechListener(self.on_speech_result)
        self.recognizer.setRecognitionListener(self.listener)

        intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "ur-PK")
        self.recognizer.startListening(intent)

    def on_speech_result(self, user_text):
        if not user_text:
            self.update_status("Awaaz clear nahi thi, dobara button dabayein.")
            return

        self.update_status(f"Aap: {user_text}\nJARVIS soch raha hai...")
        threading.Thread(target=self.handle_ai_response, args=(user_text,), daemon=True).start()

    def handle_ai_response(self, user_text):
        reply, action, target = self.ask_groq(user_text)
        self.update_status(f"JARVIS: {reply}")
        self.speak_urdu(reply)

        if action == "open_app" and target:
            Clock.schedule_once(lambda dt: self.open_any_android_app(target), 1.5)

    def ask_groq(self, prompt):
        url = "https://groq.com"
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        system_prompt = """
        Tum JARVIS ho, user ke Android phone ke AI assistant. Roman Urdu mein mukhtasar aur natural jawab do.
        Agar user koi bhi app kholne, settings kholne, ya phone control karne ko kahe, toh sirf JSON return karo:
        {"reply": "Ji sir, app khol raha hoon", "action": "open_app", "target": "app ka naam english mein (jaise whatsapp, youtube, camera, settings, tiktok, facebook, gallery, calculator)"}
        Agar aam sawal ya baat cheet ho toh:
        {"reply": "Tumhara jawab yahan", "action": "chat", "target": ""}
        Sirf valid JSON do, koi extra text nahi.
        """
        data = {
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.4
        }
        try:
            res = requests.post(url, headers=headers, json=data, timeout=15).json()
            content = res['choices'][0]['message']['content'].strip()
            if content.startswith("```"):
                content = content.replace("```json", "").replace("```", "").strip()
            parsed = json.loads(content)
            return parsed.get("reply", ""), parsed.get("action", "chat"), parsed.get("target", "")
        except Exception:
            return "Maaf kijiye, internet connection check karein.", "chat", ""

    @run_on_ui_thread
    def speak_urdu(self, text):
        if platform == 'android' and self.tts:
            self.tts.speak(text, TextToSpeech.QUEUE_FLUSH, None, "jarvis_msg")

    def open_any_android_app(self, app_name):
        if platform != 'android':
            return
        app_name = app_name.lower().strip()
        activity = PythonActivity.mActivity
        pm = activity.getPackageManager()

        if "setting" in app_name:
            activity.startActivity(Intent("android.settings.SETTINGS"))
            return

        packages = pm.getInstalledApplications(0)
        for i in range(packages.size()):
            app_info = packages.get(i)
            label = str(pm.getApplicationLabel(app_info)).lower()
            pkg_name = str(app_info.packageName).lower()
            if app_name in label or app_name in pkg_name:
                launch_intent = pm.getLaunchIntentForPackage(app_info.packageName)
                if launch_intent:
                    activity.startActivity(launch_intent)
                    return

        self.update_status(f"Maaf kijiye, '{app_name}' phone mein nahi mila.")


if __name__ == '__main__':
    JarvisAndroidApp().run()
