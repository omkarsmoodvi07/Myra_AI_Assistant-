import os
import sys
import json
import pyaudio
import speech_recognition as sr
from vosk import Model, KaldiRecognizer

# --- PATH FIXER ---
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import voice 

# ==========================================================
# 🎤 HARDWARE CONFIGURATION
# Based on your scan, try ID 1 first. If that fails, try 7, then 2.
MIC_ID = 1 
# ==========================================================

MODEL_PATH = "model"
WAKE_WORDS = ["myra", "hey myra", "hi myra", "hello myra", "ok myra", "ok mira"]

class MyraEar:
    def __init__(self):
        self.pa = pyaudio.PyAudio()
        
        if not os.path.exists(MODEL_PATH):
            print("Error: Model folder missing.")
            sys.exit(1)
        
        self.model = Model(MODEL_PATH)
        self.recognizer = sr.Recognizer()
        
        # Increase energy threshold to ignore background static
        self.recognizer.energy_threshold = 500
        self.recognizer.dynamic_energy_threshold = True

    def listen_for_wake_word(self):
        """High-sensitivity listener locked to a specific hardware ID."""
        try:
            stream = self.pa.open(
                format=pyaudio.paInt16, 
                channels=1, 
                rate=16000, 
                input=True, 
                input_device_index=MIC_ID, 
                frames_per_buffer=8000
            )
            stream.start_stream()
        except Exception as e:
            print(f"Hardware Error: Could not open Mic ID {MIC_ID}. Error: {e}")
            return None

        rec = KaldiRecognizer(self.model, 16000)
        print(f"\n[System] Myra is listening on Device ID {MIC_ID}...")
        print("Say 'Hey Myra' or 'Ok Myra' clearly.")

        while True:
            data = stream.read(4000, exception_on_overflow=False)
            if rec.AcceptWaveform(data):
                result = json.loads(rec.Result())
                text = result.get("text", "").lower()
                
                # Visual feedback: Shows you what the AI thinks it's hearing
                if text:
                    print(f"   (Detected: {text})")

                if any(word in text for word in WAKE_WORDS):
                    print("\n✨ [WAKE WORD TRIGGERED]")
                    stream.stop_stream()
                    command = self.trigger_interaction()
                    stream.start_stream()
                    return command

    def trigger_interaction(self):
        voice.speak("Yes Omkar? I am listening.")
        
        with sr.Microphone(device_index=MIC_ID) as source:
            print("[🎤 Recording Command...]")
            self.recognizer.adjust_for_ambient_noise(source, duration=0.8)
            try:
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=10)
                command = self.recognizer.recognize_google(audio)
                return command
            except:
                return None

myra_ear = MyraEar()

if __name__ == "__main__":
    while True:
        cmd = myra_ear.listen_for_wake_word()
        if cmd:
            print(f"\nFinal Command for Brain: {cmd}")
            voice.speak(f"Processing your request for: {cmd}")