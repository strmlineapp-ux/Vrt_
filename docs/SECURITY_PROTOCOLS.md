# 🛡️ VRT_ Security Protocols: The Obsidian Perimeter

## Overview
The VRT_ Ecosystem employs a "Defense in Depth" strategy to ensure that user data and system directives remain sovereign and secure.

## 1. Encryption at Rest (The Vault)
The Memory Vault (`core/memory.py`) utilizes **AES-256 encryption** via the `cryptography.fernet` library.

### Key Derivation
- **Master Key**: A `VRT_MASTER_KEY` is stored in `config.yaml`.
- **Derivation**: The system uses **PBKDF2HMAC** (Password-Based Key Derivation Function 2) with a unique salt to derive the encryption key, ensuring that the raw master key is never used directly for encryption.

### Storage
All conversational history is stored in a SQLite database (`vault/memory/vrt_sessions.db`). Sensitive content is encrypted before being written to the disk and decrypted only upon retrieval for the `InferenceBridge` or the Sling UI.

## 2. The Leapter Protocol (Logic Guardrails)
Every transaction passes through a three-stage security pipeline:
1. **Authorization**: The `VrtCoreController` verifies the `user_uid` and access level.
2. **Inference**: The request is routed to the appropriate agent.
3. **Sanitization**: The `VrtSafety` agent analyzes the output. If a response is graded as `UNSAFE` or `DESTRUCTIVE`, it is redacted before reaching the user.

## 3. Administrative Control
- **Master Admin Override**: A high-level toggle allows authorized administrators to bypass safety redactions for debugging and system calibration.
- **Vault Cleanse**: The `VrtAdmin` agent can trigger a secure purge of user history, effectively shredding the encrypted records from the SQLite database.

## 4. Network Sovereignty
The system is designed for **Local-First** deployment. By utilizing local LLM providers (Llama.cpp/Ollama), the ecosystem eliminates the need to send sensitive data to external cloud APIs.
