import os
import json
import ctypes

def get_project_root():
    """
    Returns the absolute path to the project's root directory.
    Assumes this file (utils.py) is located within the project structure.
    """
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # Adjust this path based on your project structure if utils.py is deeper
    # For now, assumes utils.py is in core/, and project root is one level up
    return os.path.abspath(os.path.join(current_dir, os.pardir))

def load_config():
    """
    Loads the config.json file from the project root.
    """
    root_path = get_project_root()
    config_path = os.path.join(root_path, "config.json")
    if not os.path.exists(config_path):
        raise FileNotFoundError("config.json not found in the project root.")
    with open(config_path, 'r') as f:
        return json.load(f)

def is_admin():
    """
    Checks if the current process has administrator privileges on Windows.
    Returns True if admin, False otherwise.
    """
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except (AttributeError, OSError):
        # Non-Windows or shell32 not available
        return False
