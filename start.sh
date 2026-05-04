#!/bin/zsh

# VRT_ Sovereign Ignition Script
# This script launches the LLM servers and the Core API in a single sequence.

echo "🚀 Igniting VRT_ Sovereign Core..."

# 0. Sovereign Preflight Guardrail
echo "🛡️  Initiating Preflight Guardrail..."
./.venv/bin/python3 core/preflight.py
if [ $? -ne 0 ]; then
    echo "❌ Preflight failed. Please resolve the issues above before igniting."
    exit 1
fi

# 0. Dependency Enforcement
# We ensure requirements are met before the preflight logic runs
./.venv/bin/pip install -r requirements.txt --quiet

# 1. Start LLM Servers (Llama.cpp)
# We launch these in the background. 
# Note: In a production environment, these would be managed by systemd or Docker.
echo "📦 Launching Agent Models (Llama.cpp)..."

# Vrt_Secretary (Port 8080)
./llama-server -m models/gemma-2b-it.gguf --port 8080 --ctx-size 2048 > logs/secretary.log 2>&1 &
echo "  - Vrt_Secretary started on port 8080"

# Vrt_Writer (Port 8081)
./llama-server -m models/gemma-9b-it.gguf --port 8081 --ctx-size 4096 > logs/writer.log 2>&1 &
echo "  - Vrt_Writer started on port 8081"

# Vrt_Admin (Port 8082)
./llama-server -m models/gemma-2b-it.gguf --port 8082 --ctx-size 2048 > logs/admin.log 2>&1 &
echo "  - Vrt_Admin started on port 8082"

# 2. Start the Core API
echo "🧠 Launching VRT_ Core API..."
# We use python3 -m uvicorn to ensure the package is found even if not in PATH
# We run this in the foreground so the user can see the logs
./.venv/bin/python3 -m uvicorn core.api:app --host 0.0.0.0 --port 8000 --reload
