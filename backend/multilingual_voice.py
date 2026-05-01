import os
import time
import threading
import pyttsx3

def speak(text):
    """
    100% Offline Text-to-Speech Engine.
    Uses native Windows voices so it never requires an internet connection.
    """
    if not text or str(text).strip() == "":
        return

    # Clean the text to prevent reading out emojis or system tags
    clean_text = text.replace("TASK COMPLETE", "").replace("✨", "").replace("⚙️", "")
    clean_text = clean_text.replace("📋", "").replace("🔄", "").replace("👍", "").replace("👎", "")
    
    # Remove backticks, asterisks, hashes, tildes, and underscores automatically
    import re
    clean_text = re.sub(r'[`*#_~>\[\]]', '', clean_text).strip()

    if not clean_text:
        return

    def _speak_thread():
        try:
            # Initialize the engine fresh every time to prevent thread crashing
            engine = pyttsx3.init()
            
            # ── SPEED OPTIMIZATION ──
            # 175 is a crisp, fast conversational speed.
            engine.setProperty('rate', 175) 
            
            # ── VOICE SELECTION ──
            # Windows usually has 'David' (Male) at index 0, and 'Zira' (Female) at index 1.
            voices = engine.getProperty('voices')
            if len(voices) > 1:
                engine.setProperty('voice', voices[1].id) # Forces the female voice
            else:
                engine.setProperty('voice', voices[0].id)
                
            # Speak the text natively (No internet required!)
            engine.say(clean_text)
            engine.runAndWait()
            
        except Exception as e:
            print(f"\n⚠️ [Local Voice Error]: Could not play audio. {e}")

    # Run in a background thread so the UI doesn't freeze while she talks
    threading.Thread(target=_speak_thread, daemon=True).start()

# For quick testing if you run this file directly
if __name__ == "__main__":
    speak("Hello! I am operating completely offline using my local voice engine.")
    time.sleep(3)