# voice/wake_word.py
import speech_recognition as sr
import threading
import time

class WakeWordDetector:
    def __init__(self, wake_word="jarvis", callback=None):
        self.wake_word = wake_word.lower()
        self.callback = callback
        self.recognizer = sr.Recognizer()
        self._listening = False
        self._thread = None
        self._stop_event = threading.Event()
        print(f"[WAKE WORD] Initialized with wake word: {self.wake_word}")

    def _listen_continuously(self):
        with sr.Microphone() as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=1) # Adjust for ambient noise once
            print("[WAKE WORD] Adjusting for ambient noise...")
            print("[WAKE WORD] Listening for wake word...")
            while not self._stop_event.is_set():
                try:
                    audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=5)
                    text = self.recognizer.recognize_google(audio).lower()
                    print(f"[WAKE WORD] Heard: {text}")
                    if self.wake_word in text:
                        print(f"[WAKE WORD] Wake word '{self.wake_word}' detected!")
                        if self.callback:
                            self.callback()
                        # After detecting the wake word and calling the callback,
                        # we should stop listening for the wake word until the main AI
                        # finishes processing and re-enables it.
                        self.stop() 
                        return
                except sr.UnknownValueError:
                    # print("[WAKE WORD] Could not understand audio")
                    pass
                except sr.WaitTimeoutError:
                    # print("[WAKE WORD] No speech detected within timeout")
                    pass
                except sr.RequestError as e:
                    print(f"[WAKE WORD] Could not request results from Google Speech Recognition service; {e}")
                except Exception as e:
                    print(f"[WAKE WORD] An unexpected error occurred: {e}")
                time.sleep(0.1) # Small delay to prevent high CPU usage

    def start(self):
        if not self._listening:
            self._listening = True
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._listen_continuously)
            self._thread.daemon = True
            self._thread.start()
            print("[WAKE WORD] Detector started.")

    def stop(self):
        if self._listening:
            self._listening = False
            self._stop_event.set()
            if self._thread and self._thread.is_alive():
                self._thread.join(timeout=1) # Give thread a moment to shut down
            print("[WAKE WORD] Detector stopped.")

    def is_listening(self):
        return self._listening

if __name__ == '__main__':
    def test_callback():
        print("Callback triggered! Wake word detected.")

    detector = WakeWordDetector(callback=test_callback)
    detector.start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopping detector.")
        detector.stop()
