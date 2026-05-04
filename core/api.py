from fastapi import FastAPI, HTTPException, Request, Response
from typing import List, Optional, Any
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import yaml
import os
from dotenv import load_dotenv
from huggingface_hub import HfApi
from PIL import Image
import io
import base64

load_dotenv()

app = FastAPI(title="VRT_ Core API")

# Enable CORS for the Sling UI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="adapters/static"), name="static")

CONFIG_PATH = 'config.yaml'

class ToggleRequest(BaseModel):
    enabled: bool

from fastapi.responses import FileResponse

@app.get("/")
async def root():
    return FileResponse("adapters/templates/index.html")

@app.get("/health")
async def health_check():
    """
    Comprehensive health check verifying all mapped agents in the Hatchery.
    """
    import httpx
    try:
        with open(CONFIG_PATH, 'r') as f:
            config = yaml.safe_load(f) or {}
        
        agent_mapping = config.get('AGENT_MAPPING', {})
        if not agent_mapping:
            return {"status": "System_Degraded", "llm": "offline", "detail": "No agents mapped in config.yaml"}

        all_online = True
        agent_statuses = {}

        async with httpx.AsyncClient() as client:
            for agent, details in agent_mapping.items():
                url = details.get('url', '').replace('/health', '') # Ensure base URL
                if not url:
                    all_online = False
                    agent_statuses[agent] = "offline"
                    continue
                
                try:
                    # Llama.cpp servers usually have /health or we can just check the root
                    # Use dynamic timeout based on a default context size (e.g. 8k)
                    timeout = calculate_dynamic_timeout(8192)
                    response = await client.get(f"{url}/health", timeout=timeout)
                    if response.status_code == 200:
                        agent_statuses[agent] = "online"
                    else:
                        all_online = False
                        agent_statuses[agent] = f"error_{response.status_code}"
                except Exception:
                    all_online = False
                    agent_statuses[agent] = "offline"

        if all_online:
            return {
                "status": "Glacier_Mint_Healthy",
                "llm": "online",
                "agents": agent_statuses
            }
        else:
            return {
                "status": "System_Degraded",
                "llm": "degraded",
                "agents": agent_statuses
            }

    except Exception as e:
        return {"status": "System_Error", "llm": "offline", "detail": str(e)}

@app.get("/system-info")
async def get_system_info():
    """
    Returns hardware diagnostics for the Setup Wizard and VRAM monitoring.
    """
    from core.system_info import VrtSystemInfo
    info = VrtSystemInfo()
    return info.get_specs()

@app.get("/setup-status")
async def get_setup_status():
    """
    Checks if the system is in first-boot state.
    """
    try:
        with open(CONFIG_PATH, 'r') as f:
            config = yaml.safe_load(f) or {}
        
        # If INITIAL_SETUP is missing or true, we are in setup mode
        is_setup_required = config.get('INITIAL_SETUP', True)
        return {"setup_required": is_setup_required}
    except FileNotFoundError:
        return {"setup_required": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/setup/engines")
async def get_engines_status():
    """
    Returns the lifecycle status of required inference engines.
    Compares detected versions against the engines_manifest.json.
    """
    import json
    from core.discovery import get_engine_status, get_binary_version
    
    try:
        with open("core/engines_manifest.json", "r") as f:
            manifest = json.load(f)
        
        installed_status = get_engine_status()
        
        # Power User Probe: Check Port 8080 for active llama-server
        import httpx
        try:
            # Short timeout to avoid blocking the API
            probe_resp = httpx.get("http://localhost:8080/health", timeout=0.5)
            if probe_resp.status_code == 200:
                # If Port 8080 is active, we treat llama_cpp as installed and active
                if 'llama_cpp' in installed_status:
                    installed_status['llama_cpp'] = 'installed'
        except Exception:
            pass

        lifecycle_status = {}
        
        for engine_id, manifest_data in manifest.items():
            binary_name = manifest_data["binary_name"]
            is_installed = installed_status.get(engine_id) == "installed"
            
            if not is_installed:
                lifecycle_status[engine_id] = {
                    "state": "missing",
                    "version": None,
                    "latest": manifest_data["current_stable"],
                    "needs_update": False,
                    "action": "install"
                }
                continue
            
            current_version = get_binary_version(binary_name)
            latest_version = manifest_data["current_stable"]
            needs_update = current_version != latest_version if current_version else True
            
            lifecycle_status[engine_id] = {
                "state": "installed",
                "version": current_version,
                "latest": latest_version,
                "needs_update": needs_update,
                "action": "update" if needs_update else "reinstall"
            }
            
        return {
            "status": "success",
            "engines": lifecycle_status
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Engine lifecycle check failed: {str(e)}")

@app.post("/setup/download-model")
async def download_model(request: Request):
    """
    Downloads a model from HuggingFace Hub.
    Expects JSON: {"repo_id": "...", "filename": "..."}
    """
    from core.preflight import SovereignPreflight
    try:
        data = await request.json()
        repo_id = data.get("repo_id")
        filename = data.get("filename")
        
        if not repo_id or not filename:
            raise HTTPException(status_code=400, detail="Missing 'repo_id' or 'filename'")
        
        preflight = SovereignPreflight()
        success, message = preflight.download_model(repo_id, filename)
        
        if success:
            return {"status": "success", "message": message}
        else:
            raise HTTPException(status_code=500, detail=message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

import traceback

@app.post("/setup/warmup")
async def warmup_engine(request: Request):
    """
    Triggers a warm-up inference check for the selected engine.
    Expects JSON: {"provider": "ollama" | "llama_cpp"}
    """
    from core.preflight import SovereignPreflight
    try:
        data = await request.json()
        provider = data.get("provider", "ollama")

        preflight = SovereignPreflight()
        success, message = preflight.warmup_check(provider)

        if success:
            return {"status": "success", "message": message}
        else:
            raise HTTPException(status_code=500, detail=message)
    except Exception as e:
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/setup/db-config")
async def configure_db(request: Request):
    """
    Updates the DATABASE_URL in config.yaml.
    Expects JSON: {"db_url": "..."}
    """
    try:
        data = await request.json()
        db_url = data.get("db_url")
        if not db_url:
            raise HTTPException(status_code=400, detail="Missing 'db_url'")
        
        with open(CONFIG_PATH, 'r') as f:
            config = yaml.safe_load(f) or {}
        
        config['DATABASE_URL'] = db_url
        
        with open(CONFIG_PATH, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)
            
        return {"status": "success", "message": f"Database configured to {db_url}"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/setup/provision")
async def provision_engine(request: Request):
    """
    Triggers the installation of a specific inference engine.
    """
    from core.preflight import SovereignPreflight
    try:
        data = await request.json()
        engine = data.get("engine")
        force = data.get("force", False)
        if not engine:
            raise HTTPException(status_code=400, detail="Missing 'engine' parameter")
        
        preflight = SovereignPreflight()
        success, message = preflight.provision_engine(engine, force=force)
        
        if success:
            return {"status": "success", "message": message}
        else:
            raise HTTPException(status_code=500, detail=message)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/setup/verify-hf-token")
async def verify_hf_token(request: Request):
    """
    Validates the Hugging Face token and saves it to .env.
    """
    try:
        data = await request.json()
        token = data.get("token")
        if not token:
            raise HTTPException(status_code=400, detail="Token is required")
        
        # Verify token using HfApi
        api = HfApi()
        api.whoami(token=token)
        
        # Save to .env
        with open(".env", "w") as f:
            f.write(f"HF_TOKEN={token}\n")
            
        return {"status": "success", "message": "Token verified and saved"}
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid HF Token: {str(e)}")

@app.get("/setup/catalog")
async def get_model_catalog(engine: str = "llama_cpp"):
    """
    Agnostic Oracle: Merges resident models, SOTA leaderboard models (engine-aware),
    and hardware-tier recommendations.
    """
    try:
        import json
        from core.system_info import VrtSystemInfo
        from core.leaderboard import LeaderboardOracle
        
        # 1. Hardware Tiering
        import platform
        info = VrtSystemInfo()
        vram = info.specs.unified_memory_gb
        os_type = platform.system()
        
        with open("core/manifest.json", "r") as f:
            manifest = json.load(f)
        
        tiers = manifest["hardware_tiers"]
        selected_tier = "low"
        if vram >= 64: selected_tier = "high"
        elif vram >= 16: selected_tier = "medium"
        
        tier_data = tiers[selected_tier]
        
        # 2. Resident Model Discovery
        from core.discovery import DiscoveryManager
        discovery = DiscoveryManager()
        resident_models = discovery.scan_resident_models()
        
        # 3. SOTA Oracle (Engine-Aware + Cloud Scout)
        oracle = LeaderboardOracle()
        
        # 3. SOTA Oracle (Cloud Scout -> Baseline)
        oracle = LeaderboardOracle()
        
        # Dynamic Cloud Scout (if token exists)
        cloud_recs = oracle.get_cloud_scout_recommendations(os_type, vram)
        
        # Baseline recommendations from manifest
        baseline_recs = oracle.get_baseline_recommendations(engine, vram, DiscoveryManager.engine_to_format(engine))
        
        # Merge and deduplicate
        consolidated_sota = []
        seen_names = set()
        
        # Priority: Cloud Scout (Dynamic) -> Baseline (Manifesto)
        for model in (cloud_recs + baseline_recs):
            name = model.get("name")
            if name and name not in seen_names:
                consolidated_sota.append(model)
                seen_names.add(name)
        
        # 4. Suggested Models (Simplified view of the baseline)
        suggested = [
            {"name": tier_data["recommended_speed"]["model"], "type": "speed", "size_gb": tier_data["recommended_speed"]["size_gb"]},
            {"name": tier_data["recommended_intelligence"]["model"], "type": "intelligence", "size_gb": tier_data["recommended_intelligence"]["size_gb"]}
        ]
        
        return {
            "status": "success",
            "tier": selected_tier,
            "vram_detected": vram,
            "engine_used": engine,
            "resident": resident_models,
            "sota": consolidated_sota,
            "suggested": suggested,
            "disclaimer": "SOTA recommendations are powered by the Strategic Oracle. Dynamic scouting is enabled via Hugging Face Cloud Intelligence."
        }
    except Exception as e:
        print(f"[ERROR] Catalog failure: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/setup/recommendations")
async def get_recommendations():
    """Deprecated: Use /setup/catalog"""
    from core.api import get_model_catalog
    # This is a shim for backward compatibility if needed, but we'll move to catalog
    return await get_model_catalog()

@app.get("/setup/models")
async def list_local_models():
    """Deprecated: Use /setup/catalog"""
    from core.api import get_model_catalog
    return await get_model_catalog()

@app.post("/setup/link-path")
async def link_model_path(request: Request):
    """
    Creates a symlink from an absolute path to the /models directory.
    Expects JSON: {"path": "/absolute/path/to/model.gguf"}
    """
    try:
        data = await request.json()
        external_path = data.get("path")
        
        if not external_path or not os.path.isabs(external_path):
            raise HTTPException(status_code=400, detail="A valid absolute path is required")
        
        if not external_path.endswith(".gguf"):
            raise HTTPException(status_code=400, detail="File must be a .gguf model")
        
        if not os.path.exists(external_path):
            raise HTTPException(status_code=404, detail="Model file not found at specified path")
        
        # Validate GGUF signature (first 4 bytes should be 'GGUF')
        with open(external_path, "rb") as f:
            signature = f.read(4)
            if signature != b"GGUF":
                raise HTTPException(status_code=400, detail="Invalid GGUF signature")
        
        model_name = os.path.basename(external_path)
        target_path = os.path.join("models", model_name)
        
        # Remove existing symlink/file if it exists
        if os.path.exists(target_path) or os.path.islink(target_path):
            os.remove(target_path)
            
        os.symlink(external_path, target_path)
        
        return {"status": "success", "message": f"Linked {model_name} to /models"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/setup/auto-config")
async def auto_config():
    """
    Automatically configures AGENT_MAPPING based on detected hardware tier.
    """
    try:
        from core.system_info import VrtSystemInfo
        info = VrtSystemInfo()
        tier_data = info.get_system_tier()

        try:
            with open(CONFIG_PATH, 'r') as f:
                config = yaml.safe_load(f) or {}
        except FileNotFoundError:
            config = {}
        
        # Generate AGENT_MAPPING based on recommendations
        recommendations = tier_data['recommendations']
        agent_mapping = {}
        
        # We assume standard ports for the auto-config
        ports = {
            "Vrt_Secretary": "8080",
            "Vrt_Writer": "8081",
            "Vrt_Admin": "8082"
        }
        
        for agent, model in recommendations.items():
            agent_mapping[agent] = {
                "provider": "llama_cpp",
                "url": f"http://localhost:{ports[agent]}",
                "model": model
            }
        
        config['AGENT_MAPPING'] = agent_mapping
        config['INITIAL_SETUP'] = False # Mark setup as complete
        
        with open(CONFIG_PATH, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)
            
        return {
            "status": "success",
            "tier": tier_data['tier'],
            "mapping": agent_mapping
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/system-usage")
async def get_system_usage():
    """
    Returns real-time memory usage for the VRAM budget bar.
    """
    from core.system_info import VrtSystemInfo
    info = VrtSystemInfo()
    return info.get_current_usage()

@app.get("/agents/status")
async def get_agents_status():
    """
    Returns the current model mapping and status for all active agents.
    """
    try:
        if not os.path.exists(CONFIG_PATH):
            return {
                "status": "maintenance",
                "message": "System awaiting configuration",
                "agents": {}
            }
            
        with open(CONFIG_PATH, 'r') as f:
            config = yaml.safe_load(f) or {}
        
        mapping = config.get('AGENT_MAPPING', {})
        return {
            "status": "success",
            "agents": mapping
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/sessions/history")
async def get_session_history(user_uid: str = "pm_user_001"):
    """
    Retrieves the conversation history for a specific user from the Vault.
    """
    try:
        if not os.path.exists(CONFIG_PATH):
            return {
                "status": "maintenance",
                "message": "System awaiting configuration",
                "history": []
            }
            
        from core.memory import VrtMemory
        memory = VrtMemory()
        history = memory.get_history(user_uid)
        return {
            "status": "success",
            "user_uid": user_uid,
            "history": history
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/toggle-admin")
async def toggle_admin(request: ToggleRequest):
    """
    Updates the admin_ui_override toggle in config.yaml.
    This is the bridge between the Sling UI and the Leapter Protocol.
    """
    try:
        if not os.path.exists(CONFIG_PATH):
            raise HTTPException(status_code=404, detail="config.yaml not found")

        with open(CONFIG_PATH, 'r') as f:
            config = yaml.safe_load(f) or {}

        # Ensure the structure exists
        if 'VRT_Toggles' not in config:
            config['VRT_Toggles'] = {}
        if 'CAPABILITIES' not in config['VRT_Toggles']:
            config['VRT_Toggles']['CAPABILITIES'] = {}

        # Update the override value
        config['VRT_Toggles']['CAPABILITIES']['admin_ui_override'] = request.enabled

        with open(CONFIG_PATH, 'w') as f:
            yaml.dump(config, f, default_flow_style=False)

        return {
            "status": "success", 
            "admin_ui_override": request.enabled,
            "message": f"Admin override set to {request.enabled}"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

def calculate_dynamic_timeout(context_size: int = 8192) -> float:
    """
    Formula: Timeout = (Base_Delay + (Context_Size / 10k) * Multiplier)
    """
    base_delay = 1.5
    multiplier = 0.5
    return base_delay + (context_size / 10000) * multiplier

async def process_adaptive_images(content: Any) -> Any:
    """
    Downscales images based on system tier to save VRAM.
    """
    from core.system_info import VrtSystemInfo
    info = VrtSystemInfo()
    tier = info.get_system_tier().get('tier', 'low')
    
    if not isinstance(content, list):
        return content
        
    processed_content = []
    for item in content:
        if isinstance(item, dict) and item.get('type') == 'image':
            # Adaptive Logic: Downscale on low/medium tiers
            if tier in ['low', 'medium']:
                try:
                    img_data = base64.b64decode(item['data'])
                    img = Image.open(io.BytesIO(img_data))
                    
                    # Max dimension for downscaling
                    max_size = 1024 if tier == 'medium' else 512
                    img.thumbnail((max_size, max_size))
                    
                    buffered = io.BytesIO()
                    img.save(buffered, format="JPEG", quality=85)
                    item['data'] = base64.b64encode(buffered.getvalue()).decode('utf-8')
                    if 'metadata' not in item:
                        item['metadata'] = {}
                    item['metadata']['processed'] = f"downscaled_to_{max_size}"
                except Exception as e:
                    print(f"[ERROR] Image processing failed: {e}")
            processed_content.append(item)
        else:
            processed_content.append(item)
            
    return processed_content

class ChatRequest(BaseModel):
    user_uid: str
    content: Any # Supports str or List[Dict]
    session_id: str = "global"

@app.post("/chat")
async def chat(request: ChatRequest):
    """
    Endpoint for the Web UI to send messages to the VRT_ Core.
    """
    from core.controller import VrtCoreController
    from models import StandardMessageObject
    
    controller = VrtCoreController()
    
    # Handle multimodal content
    content = request.content
    if isinstance(content, str):
        content = [{"text": content, "type": "text"}]
    
    # Apply adaptive image processing
    processed_content = await process_adaptive_images(content)
    
    # Create SMO from request
    smo = StandardMessageObject(
        adapter_id="Web",
        user_uid=request.user_uid,
        content=processed_content,
        metadata={"session_id": request.session_id}
    )
    
    response = await controller.process_smo(smo)
    return {"response": response}

@app.post("/webhooks/whatsapp")
async def whatsapp_webhook(request: Request):
    """
    Webhook for Sovereign WhatsApp bridge.
    Receives JSON data, processes via VrtCoreController, and returns JSON.
    """
    from adapters.whatsapp_adapter import WhatsAppAdapter
    from core.controller import VrtCoreController
    
    # 1. Parse JSON Payload
    try:
        data = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    user_uid = data.get("user_uid")
    text = data.get("text")
    
    if not user_uid or not text:
        raise HTTPException(status_code=400, detail="Missing user_uid or text in JSON payload")

    # 2. Check Channel Authorization in config.yaml
    try:
        with open(CONFIG_PATH, 'r') as f:
            config = yaml.safe_load(f) or {}
        channels = config.get('VRT_Toggles', {}).get('CHANNELS', {})
        if not channels.get('WhatsApp', False):
            # Return 403 Forbidden if WhatsApp is disabled in config
            raise HTTPException(status_code=403, detail="WhatsApp channel is currently disabled")
    except FileNotFoundError:
        raise HTTPException(status_code=500, detail="Configuration file missing")

    # 3. Process via WhatsAppAdapter and Controller
    adapter = WhatsAppAdapter()
    smo = adapter.create_smo(raw_data=data, user_uid=user_uid)
    
    controller = VrtCoreController()
    response_text = await controller.process_smo(smo)
    
    # 4. Return JSON Response
    return {"response": response_text}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
