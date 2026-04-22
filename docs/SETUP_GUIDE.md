# 🚀 VRT_ Setup Guide: Sovereign Ignition

## Overview
This guide provides the necessary steps to initialize the VRT_ Virtual Agent Ecosystem on local hardware.

## 1. Hardware Requirements
- **Architecture**: Apple Silicon (M1/M2/M3/M4/M5) preferred.
- **Memory**: Minimum 16GB Unified Memory (32GB+ recommended for larger models).
- **OS**: macOS 12.0+.

## 2. Environment Setup
### Python Version
The system requires **Python 3.9+**.

### Dependency Installation
Install the required packages using the provided `requirements.txt`:
```bash
pip install -r requirements.txt
```

### Critical Dependency Note: SSL Compatibility
Due to a known mismatch between `urllib3` v2 and LibreSSL 2.8.3 on macOS, you **must** downgrade `urllib3` to ensure the Session History loads correctly:
```bash
pip install "urllib3<2"
```

## 3. Configuration
Edit `config.yaml` to set your local model paths and ports:
- `VRT_MASTER_KEY`: Set a strong key for AES-256 encryption.
- `AGENT_MAPPING`: Map agents to their respective local LLM ports.

## 4. Launch Sequence
The system includes a preflight guardrail to verify dependencies and hardware before launch.

### Using the Ignition Script
Run the `start.sh` script to launch the ecosystem:
```bash
chmod +x start.sh
./start.sh
```

## 5. Accessing the Interface
Once the system is active, access the **Sling Control Panel** at:
`http://localhost:8000`
