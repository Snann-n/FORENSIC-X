# integrity_check.py
import os
import sys
import py_compile
import importlib
import traceback
from pathlib import Path

def get_module_path(py_file: Path, project_root: Path):
    """Converts a file path to a Python module path."""
    relative_path = py_file.relative_to(project_root)
    # Replace path separators with dots and remove .py extension
    module_path = str(relative_path.with_suffix('')).replace(os.path.sep, '.')
    return module_path

def main():
    project_root = Path(__file__).parent.resolve()
    print(f"--- PHASE 1: SYSTEM INTEGRITY CHECK ---")
    print(f"Running in project root: {project_root}\n")

    all_py_files = sorted(list(project_root.rglob("*.py")))
    
    # Exclude venv
    all_py_files = [f for f in all_py_files if "venv" not in f.parts]
    
    print(f"Found {len(all_py_files)} Python files to check.")
    
    compiled_with_errors = []
    imported_with_errors = []

    # --- Step 1: Syntax and Compilation Check ---
    print("\n--- Checking for syntax errors (compilation) ---")
    for py_file in all_py_files:
        try:
            print(f"Compiling: {py_file}...", end='')
            py_compile.compile(str(py_file), doraise=True)
            print("OK")
        except Exception as e:
            print(f"FAIL\n{e}")
            compiled_with_errors.append(py_file)

    # --- Step 2: Import Check ---
    print("\n--- Checking for import errors ---")
    # Add project root to sys.path to allow imports
    sys.path.insert(0, str(project_root))
    
    for py_file in all_py_files:
        module_path = get_module_path(py_file, project_root)
        # Skip files that are not part of a package (e.g., in the root dir) or __init__ files themselves
        if "." not in module_path or py_file.name == '__init__.py':
            continue
        try:
            print(f"Importing: {module_path}...", end='')
            importlib.import_module(module_path)
            print("OK")
        except Exception as e:
            print(f"FAIL")
            print(f"  ERROR: Could not import {module_path}")
            # Get the traceback as a string
            tb_str = traceback.format_exc()
            print(f"  TRACEBACK:\n{tb_str}")
            imported_with_errors.append(module_path)

    sys.path.pop(0)

    # --- Summary ---
    print("\n--- INTEGRITY CHECK SUMMARY ---")
    if not compiled_with_errors and not imported_with_errors:
        print("✅ All checks passed. No syntax or import errors found.")
    else:
        if compiled_with_errors:
            print(f"❌ Found {len(compiled_with_errors)} files with compilation/syntax errors:")
            for f in compiled_with_errors:
                print(f"  - {f}")
        if imported_with_errors:
            print(f"❌ Found {len(imported_with_errors)} modules with import errors:")
            for m in imported_with_errors:
                print(f"  - {m}")

if __name__ == "__main__":
    main()
