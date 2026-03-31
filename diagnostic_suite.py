# diagnostic_suite.py
import os
import sys
import logging

# Ensure project root is in path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from tools import file_carving, registry_hunter, usb_history, image_steganalysis
from core.utils import is_admin

logging.basicConfig(level=logging.INFO)

def test_tool(name, tool_module, **kwargs):
    print(f"\n[DIAGNOSTIC] Testing Tool: {name}...")
    try:
        result = tool_module.run(**kwargs)
        if "[TOOL ERROR]" in str(result):
            print(f"❌ {name} returned an error: {result}")
            return False
        else:
            print(f"✅ {name} executed successfully.")
            # print(f"Output Preview: {str(result)[:200]}...")
            return True
    except Exception as e:
        print(f"❌ {name} crashed with exception: {e}")
        return False

def main():
    print("--- FORENSIC X LIVE-FIRE DIAGNOSTIC ---")
    print(f"Admin Privileges: {'YES' if is_admin() else 'NO'}")
    
    results = []

    # 1. Test Registry Hunter (Safe to run without args)
    results.append(test_tool("Registry Hunter", registry_hunter))

    # 2. Test USB History (Requires Admin, but we can test the check)
    results.append(test_tool("USB History", usb_history))

    # 3. Test File Carving (Create a tiny dummy file to carve)
    dummy_img = os.path.join(project_root, "diag_dummy.bin")
    # PNG Magic Bytes + some junk + PNG Footer
    with open(dummy_img, "wb") as f:
        f.write(b"\x89\x50\x4E\x47\x0D\x0A\x1A\x0A" + b"JUNK_DATA" * 100 + b"\x49\x45\x4E\x44\xAE\x42\x60\x82")
    
    out_dir = os.path.join(project_root, "diag_carved")
    results.append(test_tool("File Carving", file_carving, 
                             disk_image_path=dummy_img, 
                             output_directory=out_dir))

    # Clean up
    if os.path.exists(dummy_img): os.remove(dummy_img)

    print("\n--- DIAGNOSTIC SUMMARY ---")
    if all(results):
        print("🟢 ALL CORE TOOLS OPERATIONAL.")
    else:
        print("🔴 SYSTEM DEGRADED - SOME TOOLS FAILED.")

if __name__ == "__main__":
    main()
