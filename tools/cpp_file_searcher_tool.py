# tools/cpp_file_searcher_tool.py
import subprocess
import os

TOOL_NAME = "C++ File Content Searcher"

def run(**kwargs) -> str:
    """
    Executes the C++ based file content searcher.

    Args:
        **kwargs: Keyword arguments containing 'file_path' (str) and 'search_string' (str).

    Returns:
        str: The output from the C++ tool, or an error message.
    """
    file_path = kwargs.get("file_path")
    search_string = kwargs.get("search_string")
    # Note: This tool requires the C++ project to be compiled manually.
    # From a Developer Command Prompt for Visual Studio, run:
    # cl.exe /EHsc /Fe:cpp_tools\file_content_searcher.exe cpp_tools\file_content_searcher.cpp

    executable_path = os.path.join(
        os.getcwd(),
        "cpp_tools",
        "file_content_searcher.exe"
    )

    if not os.path.exists(executable_path):
        return (
            f"[TOOL ERROR] Executable not found at '{executable_path}'.\n"
            f"Please compile the tool first. Open a 'Developer Command Prompt for VS'\n"
            f"and run the following command from the project root directory:\n"
            f"cl.exe /EHsc /Fe:{executable_path} cpp_tools\file_content_searcher.cpp"
        )

    if not file_path or not search_string:
        return "[TOOL ERROR] File path and search string arguments are required."

    try:
        command = [executable_path, file_path, search_string]
        
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=True,
            encoding='utf-8',
            timeout=60,  # 60-second timeout
            creationflags=subprocess.CREATE_NO_WINDOW
        )
        
        output = result.stdout
        if result.stderr:
            output += f"\n[STDERR]\n{result.stderr}"
            
        return output.strip()

    except FileNotFoundError:
        return f"[TOOL ERROR] Executable not found at '{executable_path}'. Please ensure the tool is compiled."
    except subprocess.TimeoutExpired:
        return f"[TOOL ERROR] The C++ tool timed out after 60 seconds."
    except subprocess.CalledProcessError as e:
        return (
            f"[TOOL ERROR] The C++ tool exited with a non-zero status code: {e.returncode}\n"
            f"  - Command: {' '.join(e.cmd)}\n"
            f"  - STDOUT: {e.stdout.strip()}\n"
            f"  - STDERR: {e.stderr.strip()}"
        )
    except Exception as e:
        return f"[TOOL ERROR] An unexpected error occurred: {str(e)}"

if __name__ == '__main__':
    # This is for direct testing of the wrapper.
    print("--- Testing C++ File Content Searcher wrapper ---")
    
    # Create a dummy file for testing
    test_file_path = "cpp_test_file.txt"
    with open(test_file_path, "w") as f:
        f.write("Hello world, this is a test.\n")
        f.write("The second line contains the keyword.\n")
        f.write("This is the third and final line.\n")
        f.write("Another keyword occurrence is here.\n")

    # Test Case 1: String Found
    print("\n--- Test Case 1: String Found ---")
    output1 = run(file_path=os.path.abspath(test_file_path), search_string="keyword")
    print(output1)

    # Test Case 2: String Not Found
    print("\n--- Test Case 2: String Not Found ---")
    output2 = run(file_path=os.path.abspath(test_file_path), search_string="not_present")
    print(output2)
    
    # Test Case 3: Invalid Arguments
    print("\n--- Test Case 3: Invalid Arguments ---")
    output3 = run(file_path="", search_string="")
    print(output3)

    # Clean up the dummy file
    os.remove(test_file_path)
