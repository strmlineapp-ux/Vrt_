# 🛡️ VRT_ Sovereign Deployment Guide

This guide provides the necessary steps to deploy the VRT_ Virtual Agent Ecosystem in "Sovereign Mode," removing all proprietary cloud dependencies and utilizing a local-first architecture.

## 🏗️ Architecture Overview
The Sovereign architecture replaces Twilio with a local Node.js bridge and uses `zrok.io` for secure tunneling.

**Flow:** `WhatsApp User` $\rightarrow$ `zrok Tunnel` $\rightarrow$ `Local Node.js Bridge (Baileys)` $\rightarrow$ `VRT_ Core API` $\rightarrow$ `LLM` $\rightarrow$ `VRT_ Core API` $\rightarrow$ `User`.

---

## 🚀 Quick-Start Deployment

### 1. The WhatsApp Bridge (Baileys/Evolution API)
To connect WhatsApp to the VRT_ Core, you must run a local bridge. We recommend the **Evolution API** or a custom **Baileys** implementation.

**Run via Docker (Recommended):**
```bash
docker run -d --name vrt-whatsapp-bridge \
  -p 8080:8080 \
  -e AUTH_API_KEY=your_secure_key \
  atendai/evolution-api:latest
```
*Configure the bridge to forward incoming messages as JSON POST requests to your VRT_ Core endpoint: `http://localhost:8000/webhooks/whatsapp`.*

### 2. The Secure Tunnel (zrok.io)
Since the VRT_ Core runs locally, you need a public URL for the bridge to send webhooks to.

**Initialize zrok:**
```bash
# 1. Authenticate (if not already done)
zrok enable <your_token>

# 2. Share the FastAPI port (8000)
zrok share public http://localhost:8000
```
*Copy the `https://...zrok.io` URL provided and set it as the Webhook URL in your WhatsApp Bridge settings.*

### 3. Master Admin Configuration
To ensure you retain control over the system and can bypass safety gates, you must define your identity in the master switchboard.

**Edit `config.yaml`:**
```yaml
VRT_Toggles:
  MASTER_ADMIN_UID: "1234567890@s.whatsapp.net" # Replace with your full WhatsApp ID
  CAPABILITIES:
    admin_ui_override: false
  CHANNELS:
    Web: true
    WhatsApp: true
```

---

## 🔐 Security & The Leapter Protocol

The system now distinguishes between **Standard Users** and the **Master Admin**.

| Feature | Standard User | Master Admin |
| :--- | :--- | :--- |
| **Secretary/Writer Access** | ✅ Allowed | ✅ Allowed |
| **Dangerous Keywords** | ❌ Blocked (L2 Handshake) | ✅ Allowed |
| **Destructive Output** | ❌ Redacted | ✅ Allowed |
| **Sling UI Override** | ❌ No Access | ✅ Full Control |

**Master Admin Logic:**
The `VrtCoreController` checks the `user_uid` of every incoming SMO against the `MASTER_ADMIN_UID` in `config.yaml`. If they match, the user is granted "Sovereign" privileges, bypassing the standard safety blocks unless the `admin_ui_override` is explicitly toggled off in the Sling UI.

---

## 🛠️ Maintenance
- **Logs**: Monitor `vrt_system.log` for transaction metadata.
- **Health**: Check `http://localhost:8000/health` to ensure the LLM bridge is online.
- **Vault**: User histories are stored in `vault/sessions/{user_uid}.json`.
