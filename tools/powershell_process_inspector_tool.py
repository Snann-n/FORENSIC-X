# tools/powershell_process_inspector_tool.py
import subprocess
import os

TOOL_NAME = "PowerShell Process Inspector"

def run(**kwargs) -> str:
    """
    Executes the PowerShell process inspector script.

    Args:
        **kwargs: Keyword arguments containing 'process_id' (str, optional).

    Returns:
        str: The output from the PowerShell script, or an error message.
    """
    process_id = kwargs.get("process_id")
    script_path = os.path.join(
        os.getcwd(), 
        "powershell_tools", 
        "process_inspector.ps1"
    )

    if not os.path.exists(script_path):
        return f"[TOOL ERROR] PowerShell script not found at '{script_path}'."

    try:
        # Using -ExecutionPolicy Bypass to ensure the script can run.
        command = [
            "powershell.exe",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            script_path
        ]
        
        # Add ProcessId as an argument if it's provided and is a valid integer
        if process_id:
            try:
                int(process_id) # Validate that it's a number
                command.extend(["-ProcessId", str(process_id)])
            except (ValueError, TypeError):
                return f"[TOOL ERROR] Invalid Process ID provided. It must be a number."

        # Execute the command
        result = subprocess.run(
            command, 
            capture_output=True, 
            text=True, 
            check=True,
            encoding='utf-8',
            timeout=60, # 60-second timeout
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        
        output = result.stdout
        if result.stderr:
            output += f"\n[STDERR]\n{result.stderr}"
            
        return output.strip() if output else "[POWERSHELL INFO] Script executed but produced no output."

    except FileNotFoundError:
        return "[TOOL ERROR] 'powershell.exe' not found. Is PowerShell installed and in the system's PATH?"
    except subprocess.TimeoutExpired:
        return "[TOOL ERROR] The PowerShell script timed out after 60 seconds."
    except subprocess.CalledProcessError as e:
        return (
            f"[TOOL ERROR] The PowerShell script exited with a non-zero status code: {e.returncode}\n"
            f"  - Command: {' '.join(e.cmd)}\n"
            f"  - STDOUT: {e.stdout.strip()}\n"
            f"  - STDERR: {e.stderr.strip()}"
        )
    except Exception as e:
        return f"[TOOL ERROR] An unexpected error occurred: {str(e)}"

if __name__ == '__main__':
    # This is for direct testing of the wrapper.
    print("--- Testing PowerShell Process Inspector wrapper ---")
    
    # Test Case 1: Inspect all processes
    print("\n--- Test Case 1: Inspecting all processes ---")
    all_processes_output = run()
    # Print only the first few lines to avoid spamming the console
    print('\n'.join(all_processes_output.split('\n')[:20]) + "\n...")

    # Test Case 2: Inspect a single, likely-to-exist process (e.g., explorer.exe on Windows)
    # Note: This is harder to test reliably without knowing a specific PID. 
    # We'll test the argument passing with a PID that might not exist.
    print("\n--- Test Case 2: Inspecting a specific process (PID 123456) ---")
    specific_process_output = run(process_id="123456")
    print(specific_process_output)
    
    # Test Case 3: Invalid argument
    print("\n--- Test Case 3: Providing an invalid argument ---")
    invalid_arg_output = run(process_id="not-a-pid")
    print(invalid_arg_output)
