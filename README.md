# 🕵️‍♂️ FORENSIC X: Tier-4 AI Forensic Command Center

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![PyQt6](https://img.shields.io/badge/UI-PyQt6-orange.svg)](https://www.riverbankcomputing.com/software/pyqt/)
[![AI Orchestration](https://img.shields.io/badge/AI-Ollama%20/%20Llama3-red.svg)](https://ollama.ai/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**FORENSIC X** is an ultra-high-performance, BlackOps-themed Digital Forensics and Incident Response (DFIR) platform. Designed as a "Glass Cockpit" for investigators, it integrates advanced AI orchestration with a comprehensive suite of professional forensic tools.

---

## 🚀 Key Evolutionary Features

### 🧠 The Neural Hub (Multi-Agent Orchestration)
Unlike standard forensic tools, FORENSIC X features a **Collaborative Multi-Agent System**.
- **Commander:** High-level strategic planning and user interface.
- **Technician:** Deep-dive technical analysis and low-level system interaction.
- **Profiler:** Behavioral analysis and pattern recognition.
- **Threat Intel:** Real-time correlation with known IOCs (Indicators of Compromise).

### 🔍 Advanced Forensic Toolsuite
- **File Carving (Engineered for Scale):** Stream-based recovery (1MB chunks) for carving JPEG, PNG, and WAV files from massive disk images without memory exhaustion.
- **Steganalysis:** Integrated LSB (Least Significant Bit) detection and extraction for images and audio.
- **Registry Hunter:** Deep-scan of HKLM/HKCU hives for persistence mechanisms (RunKeys) and user activity (MRU).
- **Memory Forensics:** Native Volatility 3 integration for RAM dump analysis.
- **Network Intelligence:** Real-time packet sniffing and BPF filtering using Scapy/Npcap.

### 🛡️ Enterprise-Grade Integrations
- **SIFT Workstation Bridge:** Asynchronous execution of `Plaso (log2timeline)`, `SleuthKit (TSK)`, and `RegRipper` via a non-blocking worker architecture.
- **Malware Analysis Sandbox:** Direct connectors for **Cuckoo Sandbox** and **Remnux** for static/dynamic malware triage.
- **Sysinternals Suite:** Automated launching and monitoring of professional Windows internals tools.

---

## 🎨 Visual Identity: The "BlackOps" HUD
The application features a cinematic, high-fidelity UI built for 24/7 SOC operations:
- **Glass Cockpit Aesthetic:** Semi-transparent, blurred surfaces with neon-amber highlights.
- **Neural Hub Visualization:** Animated nodes representing AI agent thought processes.
- **Jarvis Animation:** Real-time feedback for voice processing and system state.

---

## 🛠️ Installation & Setup

### Prerequisites
- **Python 3.9+**
- **Ollama:** Local LLM server running `llama3`.
- **Npcap:** Required for Packet Sniffer functionality.
- **Tesseract OCR:** Required for OCR Tool (must be in system PATH).

### Quick Start
1. **Clone the Repository:**
   ```bash
   git clone https://github.com/yourusername/forensic-x.git
   cd forensic-x
   ```

2. **Setup Virtual Environment:**
   ```bash
   python -m venv venv
   .\venv\Scripts\activate
   ```

3. **Install Dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Launch the Command Center:**
   ```bash
   python main.py
   ```

---

## 📂 System Architecture
```text
FORENSIC X/
├── ai/                 # Multi-Agent Logic & LLM Integration
├── core/               # Case Management, Data Bus, & Reporting
├── monitor/            # Real-time System & Registry Watchers
├── tools/              # Forensic Engines (Carver, Hasher, Steg)
├── ui/                 # PyQt6 "Glass Cockpit" & HUD Components
├── voice/              # Wake-Word & TTS/STT Engines
└── assets/             # Cinematic HUD Media & Fonts
```

---

## ⚖️ Ethics & Compliance
*FORENSIC X is intended for professional digital forensic investigation, security research, and educational purposes. Always ensure you have explicit authorization before performing forensic analysis on any system or storage media.*

**Developed by the FORENSIC X Task Force.**
