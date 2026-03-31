import subprocess
import json
import os

TOOL_NAME = "Go File Hasher"

class GoHasherTool:
    def __init__(self):
        # Determine the path to the Go executable relative to the project root
        script_dir = os.path.dirname(__file__)
        project_root = os.path.abspath(os.path.join(script_dir, '..'))
        self.go_hasher_exe_path = os.path.join(project_root, 'go_tools', 'go_file_hasher', 'go_file_hasher.exe')

    def run(self, file_path: str):
        if not os.path.exists(self.go_hasher_exe_path):
            return f"[TOOL ERROR] Executable not found: {self.go_hasher_exe_path}"
        
        if not os.path.exists(file_path):
            return f"[TOOL ERROR] File not found for hashing: {file_path}"

        try:
            # Execute the Go program as a subprocess
            command = [self.go_hasher_exe_path, file_path]
            process = subprocess.run(command, capture_output=True, text=True, check=True, timeout=120) # 120-second timeout
            
            # Parse the JSON output from the Go program
            output_json = json.loads(process.stdout)

            if output_json.get("error"):
                return f"[TOOL ERROR] Go Hasher Error: {output_json['error']}"

            # Format the output nicely
            formatted_output = f"""
Go File Hasher Results for: {output_json.get('filePath', 'N/A')}
--------------------------------------------------
MD5:      {output_json.get('md5', 'N/A')}
SHA1:     {output_json.get('sha1', 'N/A')}
SHA256:   {output_json.get('sha256', 'N/A')}
"""
            return formatted_output

        except FileNotFoundError:
            return f"[TOOL ERROR] Go hasher executable not found at '{self.go_hasher_exe_path}'. Ensure it is compiled."
        except subprocess.TimeoutExpired:
            return f"[TOOL ERROR] Go hasher timed out after 120 seconds. The file may be too large."
        except subprocess.CalledProcessError as e:
            return f"[TOOL ERROR] Go hasher command failed with exit code {e.returncode}. Stderr: {e.stderr}"
        except json.JSONDecodeError:
            return f"[TOOL ERROR] Failed to parse JSON output from Go hasher: {process.stdout}"
        except Exception as e:
            return f"[TOOL ERROR] An unexpected error occurred: {e}"

def run(**kwargs):
    """
    Module-level run function to be called by the tool loader.
    """
    file_path = kwargs.get("file_path")
    if not file_path:
        return "[TOOL ERROR] 'file_path' argument not provided."
    
    hasher_tool = GoHasherTool()
    return hasher_tool.run(file_path)

