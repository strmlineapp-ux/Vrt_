# VRT_ Project Specification (SPEC.md)

## 1. Project Core
`vrt_` is a System-Agnostic AI Shell designed to prepare, optimize, and maintain local AI environments on macOS, Windows, and Linux. It bridges raw hardware with high-level Agent logic while prioritizing data sovereignty and host stability (80% resource cap).

## 2. Execution Team Roles
- **Project Manager (PM):** Sets vision and approves milestones.
- **Architect (AI Advisor):** Designs patterns and provides high-level technical guardrails.
- **Master Orchestrator (Team Lead):** Manages execution and delivery of the production shell.
- **Feature Engineer:** Python logic, API endpoints, and hardware-inference bridges.
- **UI/UX Specialist:** JavaScript flow, CSS polish, and "Logic Gate" validation.
- **Documentation Specialist:** Maintains `SPEC.md` and `ARCHIVE.md`.
- **QA & Security Auditor:** Cross-platform pathing, error handling, and file-integrity.

## 3. Technical Architecture
- **Backend:** FastAPI (`core/api.py`)
- **Inference Scout:** AI-driven discovery (`core/leaderboard.py`)
- **Frontend:** Decoupled HTML/CSS/JS (`adapters/templates/index.html`, `adapters/static/css/style.css`, `adapters/static/js/wizard.js`)
- **Storage:** `.env` (Secrets), `config.yaml` (System State)

## 4. The "Logic Gate" Sprint Goals
The goal is to transform the Setup Wizard into a production-ready "Hard-Gate" system.

### Task A: UI/UX Validation
- Lock "Next" buttons until backend validation is successful.
- Step 1: Hardware Specs verification.
- Step 2: Engine Warmup verification.

### Task B: Oracle Scout Fix
- Ensure strictly formatted JSON parsing in `core/leaderboard.py`.
- Use `chat_completion` for reliable model list generation.

### Task C: Final Activation Guard
- Hide "Final Activation" button unless the selected model is physically present on disk (Resident).

### Task D: Documentation
- Initialize `SPEC.md` and maintain `ARCHIVE.md`.

## 5. Current System State
- Modular architecture implemented.
- Basic API endpoints for setup, catalog, and system info are active.
- Frontend wizard is functional with "Hard-Gate" locking.
- Cloud Scout integration active with robust JSON parsing.

## 6. Hardware-Aware Scaling & Power User Profiles
The system must pivot its behavior based on detected hardware capabilities to maintain stability and performance.

### Power User Profile (High-End/Dev)
- **Characteristics:** Large context windows (e.g., 131k), high VRAM, dedicated inference servers.
- **Behavioral Pivot:**
    - Increased timeout thresholds for engine warm-up and initialization.
    - Priority probing of Port 8080 for existing `llama-server` instances.
    - Optimized resource allocation for large-model inference.

### Standard Profile (Consumer PC)
- **Characteristics:** Limited VRAM, standard context windows.
- **Behavioral Pivot:**
    - Aggressive resource capping (80% cap).
    - Leaner model recommendations via the Oracle Scout.

## 7. Dynamic Agent Workspace (Hardware-Adaptive)
The Workspace is the primary interaction layer, designed to scale its capabilities based on the detected system tier.

### Multimodal SMO (Standard Message Object)
- **Structure:** Transitioned from simple text strings to content arrays supporting `text` and `image` types.
- **Adaptive Processing:**
    - **High-End:** Full-resolution image processing.
    - **Low/Medium Tier:** Automatic downscaling of images (to 512px/1024px) in `core/api.py` to prevent VRAM overflow.

### Context-Aware Timeouts
- **Dynamic Calculation:** Replaced static timeouts with a formula: `Timeout = (Base_Delay + (Context_Size / 10k) * Multiplier)`.
- **Purpose:** Ensures stability for large context windows (e.g., 131k) without timing out during heavy inference.

### Resource Telemetry ("The Fuel Gauge")
- **Real-time Monitoring:** A dedicated UI gauge polling `/system-usage`.
- **Safety Cap:** Visual warning and behavioral shift when system resource load exceeds 80%.

### Gemma 4 Native Features
- **Reasoning Trace:** A dedicated side-panel providing a step-by-step log of the agent's internal routing and processing logic.
- **Multimodal Input:** Drag-and-drop image zones with base64 encoding and adaptive backend processing.
