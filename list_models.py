import os
import sys

# Add the project root to the sys.path to allow imports
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, project_root)

from ai.llm_integration import GeminiClient

def list_gemini_models():
    print("Attempting to initialize GeminiClient to list models...")
    try:
        # Initializing GeminiClient will now print available models due to temporary debug code
        client = GeminiClient()
        print("GeminiClient initialized successfully (models listed above).")
    except ValueError as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    list_gemini_models()