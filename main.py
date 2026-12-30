import os
import sys
import json
import asyncio
import threading
import webbrowser
import requests
import edge_tts
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.clock import Clock
from kivy.utils import platform

# Yahan apni Free Groq API Key dalein (groq.com se free milti hai)
GROQ_API_KEY = "YAHAN_APNI_GROQ_API_KEY_DALEIN"

class JarvisApp(App):
    def build(self):
        self.layout = BoxLayout(orientation='vertical', padding=20, spacing=20)
        
        self.status_label = Label(
            text="JARVIS Tayyar Hai!\nNeeche button dabayein aur bolein",
            font_size='20sp',
            halign='center'
        )
        self.layout.add_widget(self.status_label)

        self.talk_btn = Button(
            text="🎙️ JARVIS Se Baat Karein",
            font_size='22sp',
            size_hint=(1, 0.3),
            background_color=(0, 0.7, 1, 1)
        )
        self.talk_btn.bind(on_press=self.start_listening_thread)
        self.layout.add_widget(self.talk_btn)

        return self.layout

    def update_status(self, text):
        Clock.schedule_once(lambda dt: setattr(self.status_label, 'text', text))

    def start_listening_thread(self, instance):
        threading.Thread(target=self.process_voice, daemon=True).start()

    def process_voice(self):
        self.update_status("Sun raha hoon... Bolein!")
        user_text = self.listen_mic()
        
        if not user_text:
            self.update_status("Awaaz samajh nahi aayi. Dobara koshish karein.")
            return

        self.update_status(f"Aap: {user_text}\nJARVIS soch raha hai...")
        ai_reply, action, target = self.ask_jarvis_brain(user_text)
        
        self.update_status(f"JARVIS: {ai_reply}")
        self.speak_text(ai_reply)
        
        if action == "open_app":
            self.execute_command(target)

    def listen_mic(self):
        # PC aur Android ke liye voice input
        try:
            import speech_recognition as sr
            r = sr.Recognizer()
            with sr.Microphone() as source:
                r.adjust_for_ambient_noise(source, duration=0.5)
                audio = r.listen(source, timeout=5)
            return r.recognize_google(audio, language="ur-PK") # Urdu + English dono samjhega
        except Exception as e:
            print("Mic Error:", e)
            return None

    def ask_jarvis_brain(self, prompt):
        url = "https://groq.com"
        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }
        
        system_prompt = """
        Tum JARVIS ho, ek smart AI voice assistant. User se Urdu/Hindi mein natural aur respectful tareeqe se baat karo.
        Agar user koi app kholne, website chalane, ya system control karne ko kahe, toh sirf JSON format mein jawab do:
        {"reply": "Ji sir, YouTube khol raha hoon", "action": "open_app", "target": "youtube"}
        Target mein app ka naam likho (jaise: youtube, whatsapp, chrome, calculator, notepad, settings, camera).
        Agar aam baat ho toh:
        {"reply": "Tumhara jawab yahan", "action": "chat", "target": ""}
        Sirf valid JSON return karo, koi extra text nahi.
        """

        data = {
            "model": "llama-3.3-70b-versatile",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.5
        }

        try:
            res = requests.post(url, headers=headers, json=data, timeout=15).json()
            content = res['choices'][0]['message']['content']
            parsed = json.loads(content)
            return parsed.get("reply", ""), parsed.get("action", "chat"), parsed.get("target", "")
        except Exception as e:
            return "Maaf kijiye, internet ya server mein masla aa raha hai.", "chat", ""

    def speak_text(self, text):
        async def _speak():
            communicate = edge_tts.Communicate(text, "ur-PK-AsadNeural") # Mardana Urdu Voice
            await communicate.save("reply.mp3")
            
            if platform == 'win':
                os.system("start /min wmplayer /play /close reply.mp3")
            elif platform == 'android':
                from jnius import autoclass
                MediaPlayer = autoclass('android.media.MediaPlayer')
                player = MediaPlayer()
                player.setDataSource("reply.mp3")
                player.prepare()
                player.start()

        asyncio.run(_speak())

    def execute_command(self, target):
        target = target.lower().strip()
        
        # Windows Control
        if platform == 'win':
            if "youtube" in target:
                webbrowser.open("https://youtube.com")
            elif "chrome" in target:
                os.system("start chrome")
            elif "notepad" in target:
                os.system("start notepad")
            elif "calculator" in target:
                os.system("start calc")
            elif "whatsapp" in target:
                webbrowser.open("https://whatsapp.com")
            elif "shutdown" in target:
                os.system("shutdown /s /t 10")
            else:
                os.system(f"start {target}")

        # Android Control
        elif platform == 'android':
            from jnius import autoclass
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            Intent = autoclass('android.content.Intent')
            Uri = autoclass('android.net.Uri')
            pm = PythonActivity.mActivity.getPackageManager()

            packages = {
                "whatsapp": "com.whatsapp",
                "youtube": "com.google.android.youtube",
                "chrome": "com.android.chrome",
                "instagram": "com.instagram.android",
                "tiktok": "com.zhiliaoapp.musically",
                "settings": "android.settings.SETTINGS"
            }

            if target in packages:
                if target == "settings":
                    intent = Intent(packages[target])
                    PythonActivity.mActivity.startActivity(intent)
                else:
                    intent = pm.getLaunchIntentForPackage(packages[target])
                    if intent:
                        PythonActivity.mActivity.startActivity(intent)

if __name__ == '__main__':
    JarvisApp().run()
