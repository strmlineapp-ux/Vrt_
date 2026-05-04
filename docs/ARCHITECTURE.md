# 🏛️ VRT_ Ecosystem Architecture

## Overview
The VRT_ Virtual Agent Ecosystem is a modular, hardware-aware AI framework designed for local deployment on high-performance hardware (Apple Silicon M5 Max). It follows a "Sovereign" architecture, ensuring data privacy and local-first execution.

## Core Components

### 1. The Brain (`core/controller.py`)
The `VrtCoreController` orchestrates the flow of information using the **Leapter Protocol**:
- **Pre-Inference**: Authorization and routing.
- **Inference**: Execution via the `InferenceBridge`.
- **Post-Inference**: Sanitization via `VrtSafety`.

### 2. The Limbs (Adapters)
The system uses an Adapter Pattern to normalize inputs into **Standard Message Objects (SMO v2.0)**.
- **Web Adapter**: FastAPI-based interface.
- **WhatsApp Adapter**: JSON-based bridge for external communication.

### 3. The Agent Squad (`vrt_services/`)
- **Vrt_Secretary**: Handles scheduling, coordination, and initial triage.
- **Vrt_Writer**: Specializes in high-impact, evocative content creation.
- **Vrt_Safety**: The guardian that grades responses (SAFE, UNSAFE, DESTRUCTIVE).
- **Vrt_Admin**: System administrator with "Vault Cleanse" capabilities.

### 4. The Memory Vault (`core/memory.py`)
A persistence layer using SQLite with **AES-256 encryption at rest**. It provides:
- **Context Window Injection**: Automatic retrieval of historical context.
- **Secure Deletion**: Ability to purge specific user history or the entire vault.

## Data Flow
`User Input` $\rightarrow$ `Adapter` $\rightarrow$ `SMO` $\rightarrow$ `Controller` $\rightarrow$ `InferenceBridge` $\rightarrow$ `LLM` $\rightarrow$ `Safety Filter` $\rightarrow$ `Adapter` $\rightarrow$ `User Output`
