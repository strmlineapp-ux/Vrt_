# 🛠️ VRT_ Bootstrap Process: The Sovereign Ignition

The bootstrap process is the critical sequence that transforms a cold installation into a fully operational AI ecosystem. It is managed by the `SovereignPreflight` system (`core/preflight.py`) and the `start.sh` ignition script.

## 1. The Preflight Guardrail (`core/preflight.py`)
Before the system launches, the Preflight system performs a series of "Sovereign Checks" to prevent runtime crashes and resource exhaustion.

### A. Environment Audit
- **Virtual Environment Check**: Verifies if the system is running in a `venv`. If not, it issues a warning to prevent global Python package pollution.
- **Dependency Enforcement**: Scans for required packages (`psutil`, `fastapi`, `uvicorn`, `yaml`, `httpx`). If any are missing, the bootstrap process halts immediately.

### B. System Sanitation
- **Socket Clearance**: Scans for "zombie" processes occupying required ports (8000, 8080, 8081, 8082). It forcefully kills these processes to ensure the API and LLM providers can bind to their ports without `Address already in use` errors.
- **Directory Integrity**: Ensures that critical system paths (`vault/sessions`, `logs`) exist. If they are missing, the system creates them automatically.

### C. Hardware Validation
- **VRAM Budgeting**: Reads the `AGENT_MAPPING` from `config.yaml` and calculates the total estimated VRAM required for all active agents.
- **Unified Memory Check**: Detects the system's total RAM (Unified Memory on Apple Silicon). If the required VRAM exceeds available memory, the system halts to prevent catastrophic swapping or kernel panics.

## 2. The Ignition Sequence (`start.sh`)
Once preflight is successful, the ignition script executes the final launch:

1. **Preflight Execution**: Runs `python3 core/preflight.py`.
2. **API Launch**: Starts the FastAPI server using `python3 -m uvicorn core.api:app`.
3. **Agent Activation**: Initializes the `VrtCoreController` and maps the agents to their respective local LLM providers.

## 3. First-Boot Experience (The Setup Wizard)
If the system detects it is the first time it has been launched (via `/setup-status`), it triggers the **Sovereign Setup Wizard** in the Sling UI:
- **Hardware Handshake**: Displays detected CPU and RAM specs.
- **Provider Selection**: Allows the user to choose between `Llama.cpp` or `Ollama`.
- **Auto-Configuration**: Writes the initial `AGENT_MAPPING` to `config.yaml` based on the selected hardware tier and provider.
