# tools/voice_settings.py
from voice.voice_engine import get_available_voices, set_voice

TOOL_NAME = "Voice Settings"

def run(**kwargs) -> str:
    """
    Manages the AI's voice settings, including listing available voices and setting a new one.

    Args:
        **kwargs: A dictionary containing tool arguments.
                     Expected keys:
                     - "action" (str): "list_voices" or "set_voice".
                     - "voice_id" (str, optional): Required if action is "set_voice". The ID of the voice to set.

    Returns:
        str: A message indicating the result of the voice setting operation or a list of available voices.
    """
    action = kwargs.get("action", "").lower()

    if action == "list_voices":
        voices = get_available_voices()
        if voices:
            output = "Available Voices:\n"
            for i, voice in enumerate(voices):
                output += f"  {i+1}. Name: {voice['name']} (ID: {voice['id']})\n"
            return output
        else:
            return "[VOICE SETTINGS ERROR] No speech voices found on your system."
    elif action == "set_voice":
        voice_id = kwargs.get("voice_id")
        if voice_id:
            available_voices = get_available_voices()
            found_voice = None
            for voice in available_voices:
                if voice['id'] == voice_id or voice['name'].lower() == voice_id.lower():
                    found_voice = voice
                    break
            
            if found_voice:
                set_voice(found_voice['id'])
                return f"[VOICE SETTINGS] Voice successfully set to: {found_voice['name']}"
            else:
                return f"[VOICE SETTINGS ERROR] Voice with ID or Name '{voice_id}' not found. Use 'list voices' to see available options."
        else:
            return "[VOICE SETTINGS ERROR] 'voice_id' argument is required for 'set_voice' action."
    else:
        return "[VOICE SETTINGS ERROR] Invalid action specified. Use 'list_voices' or 'set_voice'."
