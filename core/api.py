from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import yaml
import os

app = FastAPI(title="VRT_ Core API")

# Enable CORS for the Sling UI
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
                    response = await client.get(f"{url}/health", timeout=1.5)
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

@app.post("/setup/auto-config")
async def auto_config():
    """
    Automatically configures AGENT_MAPPING based on detected hardware tier.
    """
    try:
        from core.system_info import VrtSystemInfo
        info = VrtSystemInfo()
        tier_data = info.get_system_tier()
        
        with open(CONFIG_PATH, 'r') as f:
            config = yaml.safe_load(f) or {}
        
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

class ChatRequest(BaseModel):
    user_uid: str
    text: str
    session_id: str = "global"

@app.post("/chat")
async def chat(request: ChatRequest):
    """
    Endpoint for the Web UI to send messages to the VRT_ Core.
    """
    from core.controller import VrtCoreController
    from models import StandardMessageObject
    
    controller = VrtCoreController()
    
    # Create SMO from request
    smo = StandardMessageObject(
        adapter_id="Web",
        user_uid=request.user_uid,
        content={"text": request.text, "type": "text"},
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
