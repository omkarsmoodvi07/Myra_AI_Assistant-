import edge_tts
import asyncio
import pygame
import os

# Initialize pygame mixer for audio playback
pygame.mixer.init()

# The exact high-fidelity Microsoft voice you requested
VOICE_MODEL = "en-US-AriaNeural"
AUDIO_FILE = "myra_response.mp3"

async def _generate_audio(text):
    """
    Asynchronously reaches out to the Edge API to generate the voice chunk.
    It saves it locally as an MP3.
    """
    communicate = edge_tts.Communicate(text, VOICE_MODEL)
    await communicate.save(AUDIO_FILE)

def speak(text):
    """
    The master function that your chatbot.py calls.
    It generates the audio, plays it smoothly, and deletes the file when done.
    """
    try:
        # 1. Generate the audio file (blocks until generation is complete)
        asyncio.run(_generate_audio(text))

        # 2. Load and play the audio file using pygame
        pygame.mixer.music.load(AUDIO_FILE)
        pygame.mixer.music.play()

        # 3. Wait until the audio finishes speaking
        while pygame.mixer.music.get_busy():
            pygame.time.Clock().tick(10)

        # 4. Cleanup: Unload the file from memory
        pygame.mixer.music.unload()
        
        # 5. Delete the temporary MP3 to keep the workspace clean
        if os.path.exists(AUDIO_FILE):
            os.remove(AUDIO_FILE)

    except Exception as e:
        print(f"[Voice Engine Error]: {e}")

if __name__ == "__main__":
    # Test it locally before plugging it into the chatbot!
    print("Testing Aria Neural Voice Engine...")
    speak("Hello Omkar. My vocal system has been successfully upgraded to Aria Neural. All systems are online.")