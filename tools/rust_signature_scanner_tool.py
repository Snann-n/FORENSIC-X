import subprocess
import os

TOOL_NAME = "Rust File Signature Scanner"

def run(**kwargs) -> str:
    """
    Executes the Rust-based file signature scanner.

    Args:
        **kwargs: Keyword arguments containing 'file_path' (str) and 'signature' (str).

    Returns:
        str: The output from the scanner, or an error message.
    """
    file_path = kwargs.get("file_path")
    signature = kwargs.get("signature")
    # Note: This tool requires the Rust project to be compiled manually.
    # Run the following command from the project root:
    # cargo build --release --manifest-path rust_tools/rust_signature_scanner/Cargo.toml

    executable_path = os.path.join(
        os.getcwd(), 
        "rust_tools", 
        "rust_signature_scanner", 
        "target", 
        "release", 
        "rust_signature_scanner.exe"
    )

    if not os.path.exists(executable_path):
        return (
            f"[TOOL ERROR] Executable not found at '{executable_path}'.\n"
            f"Please compile the tool first by running:\n"
            f"cargo build --release --manifest-path rust_tools/rust_signature_scanner/Cargo.toml"
        )

    if not file_path or not signature:
        return "[TOOL ERROR] File path and signature arguments are required."

    try:
        command = [
            executable_path,
            "--file",
            file_path,
            "--signature",
            signature,
        ]
        
        result = subprocess.run(command, capture_output=True, text=True, check=True, creationflags=subprocess.CREATE_NO_WINDOW, timeout=120)
        
        output = result.stdout
        if result.stderr:
            output += f"\n[STDERR]\n{result.stderr}"
            
        return output.strip()

    except FileNotFoundError:
        return f"[TOOL ERROR] Executable not found at '{executable_path}'. Please ensure the tool is compiled."
    except subprocess.TimeoutExpired:
        return f"[TOOL ERROR] The scanner timed out after 120 seconds. The file may be too large."
    except subprocess.CalledProcessError as e:
        return (
            f"[TOOL ERROR] The scanner exited with a non-zero status code: {e.returncode}\n"
            f"  - Command: {' '.join(e.cmd)}\n"
            f"  - STDOUT: {e.stdout.strip()}\n"
            f"  - STDERR: {e.stderr.strip()}"
        )
    except Exception as e:
        return f"[TOOL ERROR] An unexpected error occurred: {str(e)}"

if __name__ == '__main__':
    # This is for direct testing of the wrapper.
    # To use this, you must have a test file.
    # For example, create a file named 'test.txt' with some content.
    print("Testing Rust File Signature Scanner wrapper...")
    
    # Create a dummy file for testing
    test_file_path = "dummy_test_file.bin"
    with open(test_file_path, "wb") as f:
        f.write(b'\x01\x02\x03\xFF\xD8\xFF\xE0\x04\x05\x06')

    # Test Case 1: Signature Found
    print("\n--- Test Case 1: Signature Found ---")
    output1 = run(file_path=os.path.abspath(test_file_path), signature="ffd8ffe0")
    print(output1)

    # Test Case 2: Signature Not Found
    print("\n--- Test Case 2: Signature Not Found ---")
    output2 = run(file_path=os.path.abspath(test_file_path), signature="aabbcc")
    print(output2)
    
    # Test Case 3: No arguments
    print("\n--- Test Case 3: Invalid Arguments ---")
    output3 = run(file_path="", signature="")
    print(output3)

    # Clean up the dummy file
    os.remove(test_file_path)
