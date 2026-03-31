# SDKs and External Tools

FORENSIC X is designed to integrate with a variety of external Software Development Kits (SDKs) and forensic tools. While FORENSIC X does not provide its own comprehensive SDK, it facilitates the use of third-party libraries and tools to expand its capabilities.

## Python Environment

Your custom tools will run within the FORENSIC X Python virtual environment. You can install any Python packages required by your tools using `pip`.

```bash
.\venv\Scripts\pip install your-package-name
```

## Integrating External Binaries / Tools

For tools that are external executables (e.g., `tesseract`, `adb`, `volatility`), FORENSIC X expects these to be installed and configured on the system's PATH, or their paths explicitly provided in your tool's logic.

Refer to `tools/tool_installer.py` for examples of how FORENSIC X guides users through the installation of such tools.

## Recommended SDKs/Libraries for Digital Forensics:

-   **Python `os` and `subprocess` modules**: For interacting with the operating system and running external commands.
-   **`psutil`**: For system and process monitoring.
-   **`scapy`**: For packet sniffing and crafting (requires Npcap on Windows).
-   **`python-registry`**: For parsing Windows Registry hives.
-   **`Pillow` (PIL)**: For image processing.
-   **`pytesseract`**: Python wrapper for Tesseract OCR.
-   **`Volatility Framework`**: For memory forensics (external tool).

Remember to check the licensing of any third-party SDKs or tools you integrate.