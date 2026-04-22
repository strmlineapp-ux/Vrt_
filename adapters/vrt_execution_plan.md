# 📑 VRT_ EXECUTION PLAN: VIRTUAL AGENT ECOSYSTEM
**Project Code:** Vrt_ (Vert Line)
**System Architecture:** Modular Octopus (Adapter Pattern)
**Core Logic:** Gemini 3 Flash + Leapter Protocol Layer

## 0. WORKSPACE INITIALIZATION (ANTIGRAVITY PREP)
**Action:** Provide Google Antigravity with the standardized BaseAdapter and SMO Schema.
**Goal:** Ensure the initial codebase follows the Modular Octopus (Adapter Pattern) from line one.

## 1. IDENTITY & VISUAL SPECIFICATIONS
The system operates on a dual-theme logic. All UI components must adhere to the following hex/HSL constants derived from the primary brand hues.

| Element | Light Theme (Clinical/Systemic) | Dark Theme (Immersive/Execution) |
| :--- | :--- | :--- |
| **Primary Hue** | Glacier Mint (HSL: 165, 80%, 45%) | Copper Ember (HSL: 25, 75%, 50%) |
| **Surface** | bg-muted (Low-sat Mint/Grey) | bg-muted (Low-sat Copper/Black) |
| **Typography** | Roboto (300/400/700 weight) | Roboto (300/400/700 weight) |
| **Symbols** | Material Symbols (Variable) | Material Symbols (Variable) |
| **Motion** | 0.3s ease-in-out transition | 0.3s ease-in-out transition |

## 2. SYSTEM ARCHITECTURE (THE OCTOPUS)

### 2.1. Adapter Layer (The Limbs)
Standardize all incoming platform data (WhatsApp, Telegram, Web) into a Standard Message Object (SMO).
- **File Structure:** `/adapters/[platform]_adapter.py`
- **Requirement:** All adapters must inherit from a `BaseAdapter` Abstract Base Class.

**SMO Schema (Initial):**
```json
{
  "adapter_id": "string",
  "user_uid": "string",
  "payload": "string/blob",
  "metadata": "dict",
  "timestamp_utc": "datetime"
}
```

### 2.2. The Core Controller (The Brain)
Processes the SMO through the following pipeline:
1. **Ingestion:** Receive SMO from Adapter.
2. **Context Retrieval:** Fetch user history/preferences from The Vault.
3. **Protocol Filter (Leapter):** Validate request against `config.yaml` (Hardcoded safety/business rules).
4. **Inference:** Execute Gemini 3 Flash call with distilled system prompts.
5. **Routing:** Send response object back to the originating `adapter_id`.

## 3. DEVELOPMENT ROADMAP

### Phase 1: Environment & Orchestration
- **Stack:** Python 3.11+, FastAPI, Uvicorn.
- **Config:** Centralized `settings.py` managing API keys for Meta (WhatsApp), Telegram, and Google AI Studio.
- **Action:** Generate project skeleton with `/services`, `/adapters`, and `/vault` directories.

### Phase 2: The Leapter Layer (Logic Guardrails)
- **Implementation:** A middleware validation layer.
- **Constraint 01:** Any destructive action (Calendar deletion, Client messaging) requires a Handshake (Boolean confirmation).
- **Constraint 02:** Data must be stored in the Vault before response transmission.

### Phase 3: Agent Squad Deployment
Deploy three specialized agents within the Core:
- **Vrt_Secretary:** Handles scheduling, `calendar_v3`, and reminders.
- **Vrt_Writer:** Handles `email_drafting`, `copy_optimization`, and translation.
- **Vrt_Safety:** Pre-transmission filter to ensure output adheres to brand constraints.

### Phase 4: UI/UX Calibration
- **Navigation:** Tab-based (Icon + Text).
- **Controls:** Replace text forms with Tactile Sliders (e.g., Temperature, Response Length).
- **Visual Feedback:** Apply Glacier Mint (Light) or Copper Ember (Dark) to all active state borders and action buttons.

## 4. DATA & PRIVACY (THE VAULT)
- **Encryption:** AES-256 at rest.
- **Sovereignty:** All logs and client metadata are stored locally/privately; only distilled prompts are sent to the LLM.
- **State Management:** Use the Sling (Side-Panel) for real-time monitoring of agent token usage and active sessions.

---

## 🛠️ Technical Specifications

### Standardized Message Object (SMO) v2.0
To eliminate ambiguity for the `Vrt_Writer` agent, the payload is now explicitly typed.
```json
{
  "adapter_id": "string",
  "user_uid": "string",
  "content": {
    "text": "string",
    "media_url": "string (optional)",
    "type": "text | image | audio | document"
  },
  "metadata": {
    "channel_authorized": "boolean",
    "is_admin": "boolean"
  },
  "timestamp_utc": "datetime"
}
```

### Capability Toggles (The "VRT_Toggles")
The `config.yaml` acts as the master switchboard. The Core Controller must check these toggles before routing any intent.
- **CHANNELS:** `whatsapp: true`, `telegram: true`, `web: true`.
- **CAPABILITIES:** `calendar_edit: false`, `email_send: true`, `vault_admin: false`.

### Phase 2 Update: The MCP & Tiered Handshake
- **MCP Server Implementation:** Use the Model Context Protocol as the bridge between the Python Core and the Leapter Protocol Layer.
- **Tiered Authorization:**
    - **Level 1 (Chat):** For non-destructive actions (e.g., drafting), the bot asks for a "Yes" in the chat thread.
    - **Level 2 (Admin UI):** For destructive actions (e.g., deleting data), the bot triggers a notification in the Sling (Side-Panel). The action remains blocked until physically toggled in the UI.

---

## 💻 Implementation Artifacts

### A. The Base Adapter (Abstract Base Class)
```python
from abc import ABC, abstractmethod
import datetime

class BaseAdapter(ABC):
    """
    Abstract Base Class for all VRT_ communication limbs.
    Ensures every platform speaks the same Standard Message Object (SMO).
    """
    def __init__(self, adapter_id: str, config: dict):
        self.adapter_id = adapter_id
        self.config = config

    @abstractmethod
    async def send_to_user(self, user_uid: str, content: dict):
        """Send standardized response back to the platform."""
        pass

    def create_smo(self, user_uid: str, text: str, media_type: str = "text"):
        """Wraps incoming data into the standardized VRT_ format."""
        return {
            "adapter_id": self.adapter_id,
            "user_uid": user_uid,
            "content": {"text": text, "type": media_type},
            "metadata": {"channel_authorized": self.config.get("enabled", False)},
            "timestamp_utc": datetime.datetime.utcnow().isoformat()
        }
```

### B. The Capability Gatekeeper (Core Logic)
```python
class VrtCoreController:
    def __init__(self, toggles: dict):
        self.toggles = toggles  # Loaded from config.yaml

    async def process_request(self, smo: dict):
        # 1. Check if the originating channel is toggled ON
        if not smo["metadata"]["channel_authorized"]:
            return "ERROR: Access via this channel is currently disabled."

        # 2. Protocol Filter (Leapter/MCP Bridge)
        # If intent is 'delete', check if admin_ui_handshake is enabled
        intent = "delete_calendar_event" # Example derived from Inference
        
        if "delete" in intent and not self.toggles["CAPABILITIES"]["admin_ui_override"]:
            return "SECURITY: Action requires authorization in the VRT_Vault Admin UI."
        
        # 3. Proceed to Inference if toggles pass...
        return "PROCEED"
```

### 🎨 Visual Component Tip
Tailwind config for Glacier Mint and Copper Ember:
```javascript
// tailwind.config.js
module.exports = {
  theme: {
    extend: {
      colors: {
        'vrt-glacier': 'hsl(165, 80%, 45%)', // Light Theme Primary
        'vrt-ember': 'hsl(25, 75%, 50%)',    // Dark Theme Primary
      }
    }
  }
}
```
