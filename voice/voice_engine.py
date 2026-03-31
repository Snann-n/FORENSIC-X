# voice/voice_engine.py
import speech_recognition as sr
import pyttsx3
import os

# Initialize the TTS engine
engine = pyttsx3.init()

def get_available_voices():
    """Returns a list of available TTS voices."""
    voices = engine.getProperty('voices')
    return [{"id": v.id, "name": v.name} for v in voices]

def get_current_voice():
    """Returns the name of the currently active TTS voice."""
    return engine.getProperty('voice')

def set_voice(voice_name_or_id: str):
    """Sets the TTS voice."""
    engine.setProperty('voice', voice_name_or_id)
    return f"Voice set to {voice_name_or_id}"

def speak(text: str, speed_multiplier: float = 1.0):
    """Converts text to speech using pyttsx3 and plays it."""
    try:
        rate = engine.getProperty('rate')
        engine.setProperty('rate', int(rate * speed_multiplier))
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        print(f"[VOICE ENGINE] Error during pyttsx3 speech synthesis or playback: {e}")

def listen() -> str:
    """Listens for speech input and converts it to text."""
    print("[VOICE ENGINE] Listening...")
    r = sr.Recognizer()
    with sr.Microphone() as source:
        r.adjust_for_ambient_noise(source)
        audio = r.listen(source)

    try:
        text = r.recognize_google(audio)
        print(f"[VOICE ENGINE] Recognized: {text}")
        return text
    except sr.UnknownValueError:
        print("[VOICE ENGINE] Could not understand audio.")
        return ""
    except sr.RequestError as e:
        print(f"[VOICE ENGINE] Could not request results from Google Speech Recognition service; {e}")
        return ""
    except Exception as e:
        print(f"[VOICE ENGINE] An unexpected error occurred during listening: {e}")
        return ""
