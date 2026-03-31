# 💀 FORENSIC X: Tier-4 Digital Forensic AI Command Center

![Status](https://img.shields.io/badge/STATUS-OPERATIONAL-green?style=for-the-badge&logo=opsgenie)
![Security](https://img.shields.io/badge/SECURITY-ULTRA_BLACK_OPS-orange?style=for-the-badge)
![License](https://img.shields.io/badge/LICENSE-MIT-blue?style=for-the-badge)

**FORENSIC X** is a high-performance, AI-driven digital forensics platform designed for rapid artifact extraction, behavioral profiling, and incident response. Featuring a futuristic "Glass Cockpit" HUD UI, it integrates multi-agent AI orchestration with a comprehensive suite of professional forensic tools.

---

## ⚡ MISSION CAPABILITIES

### 🤖 Neural Hub & AI Orchestration
*   **Multi-Agent Conference Room:** Collaborative analysis between specialized AI personas (Commander, Technician, Analyst, Profiler).
*   **Holographic Response Cards:** Dynamic, AI-generated insights for rapid case assessment.
*   **Autonomous Tool Execution:** AI-driven selection and execution of forensic modules based on investigation needs.

### 🔍 Forensic Toolsuite
*   **Host Artifacts:** USB History, Registry Hunter, Event Log Explorer, Process Inspector.
*   **Network Intelligence:** Real-time Packet Sniffer, SIFT-integrated connection management.
*   **Mobile Forensics:** AXIOM Parser, Chip-Off Decoder, Oxygen Bridge, UFED Loader integration.
*   **Malware Analysis:** Cuckoo Sandbox submission, REMnux static analysis, and YARA-based signature scanning.
*   **Deep Carving:** Stream-based file carving for large-scale data recovery without memory exhaustion.

### 🖥️ Tactical HUD Interface
*   **Glass Cockpit Aesthetic:** Semi-transparent UI with high-contrast amber/orange neon glow.
*   **Real-time Monitoring:** Live telemetry for filesystem changes, registry modifications, and system resources.
*   **Case Management:** Automated HTML report generation with full chain-of-custody logging.

---

## 🛠️ DEPLOYMENT INSTRUCTIONS

### 1. Prerequisites
Ensure the following are installed on your workstation:
*   **Python 3.10+**
*   **Ollama:** [Download here](https://ollama.com/) (Required for AI Agent).
*   **Npcap:** [Download here](https://npcap.com/) (Required for Packet Sniffer).
*   **Tesseract OCR:** [Download here](https://github.com/tesseract-ocr/tesseract) (Required for OCR Tool).

### 2. Neural Setup (Ollama)
Initialize the AI model for the Command Center:
```bash
ollama run llama3
```

### 3. Installation
Clone the repository and initialize the tactical environment:
```bash
git clone https://github.com/Snann-n/FORENSIC-X.git
cd FORENSIC-X
python -m venv venv
source venv/bin/activate  # On Windows: .\venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Configuration
Create your configuration file from the provided template:
```bash
cp config_template.json config.json
```
Edit `config.json` to include your API keys (Gemini, Groq) and point to your local Ollama instance.

---

## 🚀 EXECUTION
To launch the Command Center:
```bash
python main.py
```

---

## ⚠️ FORENSIC INTEGRITY WARNING
> **ATTENTION:** This system is capable of interacting with live system artifacts. Always ensure you are working within a legally authorized scope. Any action taken by the AI agent should be validated to preserve the integrity of the evidence and the chain of custody.

---

## 📜 LICENSE
Distributed under the **MIT License**. See `LICENSE` for more information.

**[INTERNAL USE ONLY - TIER 4 ACCESS REQUIRED]**
