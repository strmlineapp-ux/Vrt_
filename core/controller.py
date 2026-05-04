import yaml
import asyncio
from models import StandardMessageObject

class VrtCoreController:
    """
    The Brain of the VRT_ Ecosystem.
    Acts as the Gatekeeper between adapters and the LLM, 
    enforcing the Leapter Protocol via config.yaml.
    """
    
    def __init__(self, config_path: str = 'config.yaml'):
        self.config_path = config_path
        self.toggles = self._load_config()
        self.lock = asyncio.Lock()

    def _load_config(self) -> dict:
        """Loads the master configuration from config.yaml."""
        try:
            with open(self.config_path, 'r') as f:
                return yaml.safe_load(f) or {}
        except FileNotFoundError:
            return {}
        except yaml.YAMLError:
            return {}

    async def process_smo(self, smo: StandardMessageObject) -> str:
        """
        Processes a Standard Message Object through the Gatekeeper logic.
        Returns a response string or 'PROCEED' if all checks pass.
        """
        async with self.lock:
            # Dynamic reload of config to ensure UI toggles are immediate
            config = self._load_config()
            toggles = config.get('VRT_Toggles', {})

            # 1. Channel Authorization Check
            channels = toggles.get('CHANNELS', {})
            if not channels.get(smo.adapter_id, False):
                return "ERROR: Channel Unauthorized."

            # 2. Safety Check (The Handshake)
            content_text = smo.content.get('text', '').lower()
            dangerous_keywords = ['delete', 'remove', 'admin', 'override', 'system']
            
            if any(keyword in content_text for keyword in dangerous_keywords):
                # Check if user is Master Admin or if UI override is active
                master_admin = toggles.get('MASTER_ADMIN_UID')
                capabilities = toggles.get('CAPABILITIES', {})
                
                is_admin = (master_admin and smo.user_uid == master_admin)
                is_override = capabilities.get('admin_ui_override', False)
                
                if not (is_admin or is_override):
                    return "SECURITY: Level 2 Handshake required in the Sling."

            # 3. All checks passed - Route to appropriate Agent
            from vrt_services.secretary import VrtSecretary
            from vrt_services.writer import VrtWriter
            from vrt_services.safety import VrtSafety
            from core.memory import VrtMemory
            from core.logger import vrt_logger
            
            # Initialize Memory and Safety
            memory = VrtMemory()
            safety = VrtSafety()
            
            # Agent Mapping from config
            agent_mapping = config.get('AGENT_MAPPING', {})
            
            # Retrieve context from The Vault using user_uid for segregation
            context = memory.format_context(smo.user_uid)
        
            # Intent-based routing
            content_text = smo.content.get('text', '').lower()
            
            # 1. Admin Routing (Highest Priority)
            admin_keywords = ['specs', 'hardware', 'vram', 'system info', 'diagnostics', 'admin', 'setup']
            if any(keyword in content_text for keyword in admin_keywords):
                from vrt_services.admin import VrtAdmin
                admin_cfg = agent_mapping.get('Vrt_Admin', {})
                admin = VrtAdmin(config=admin_cfg)
                response = admin.handle_request(smo, context=context)
            
            # 2. Writer Routing
            elif any(keyword in content_text for keyword in ['write', 'draft', 'email', 'report', 'content', 'letter', 'document']):
                from vrt_services.writer import VrtWriter
                writer_cfg = agent_mapping.get('Vrt_Writer', {})
                writer = VrtWriter(config=writer_cfg)
                response = writer.handle_request(smo, context=context)
            
            # 3. Default: Secretary Routing
            else:
                from vrt_services.secretary import VrtSecretary
                sec_cfg = agent_mapping.get('Vrt_Secretary', {})
                secretary = VrtSecretary(config=sec_cfg)
                response = secretary.handle_request(smo, context=context)

            # --- Safety Layer (The Final Gate) ---
            sanitized_response, grade = safety.sanitize(response)
            
            # Determine if the user has override privileges for the output
            master_admin = toggles.get('MASTER_ADMIN_UID')
            capabilities = toggles.get('CAPABILITIES', {})
            is_admin = (master_admin and smo.user_uid == master_admin)
            is_override = capabilities.get('admin_ui_override', False)
            has_privilege = is_admin or is_override

            if grade == "DESTRUCTIVE":
                if not has_privilege:
                    response = sanitized_response
                    vrt_logger.log_transaction(agent="Vrt_Safety", action="Blocked", user_id=smo.user_uid)
                else:
                    admin_type = "Master Admin" if is_admin else "UI Override"
                    print(f"[SECURITY] {admin_type} active. Allowing DESTRUCTIVE response.")
                    vrt_logger.log_transaction(agent="Vrt_Safety", action=f"Allowed ({admin_type})", user_id=smo.user_uid)
            elif grade == "UNSAFE":
                if not has_privilege:
                    response = sanitized_response
                    vrt_logger.log_transaction(agent="Vrt_Safety", action="Redacted", user_id=smo.user_uid)
                else:
                    admin_type = "Master Admin" if is_admin else "UI Override"
                    print(f"[SECURITY] {admin_type} active. Allowing UNSAFE response.")
                    vrt_logger.log_transaction(agent="Vrt_Safety", action=f"Allowed ({admin_type})", user_id=smo.user_uid)
            else:
                vrt_logger.log_transaction(agent="Vrt_Safety", action="Allowed", user_id=smo.user_uid)

            # Save the interaction to The Vault (User message + Agent response)
            # We create a dummy SMO for the assistant's response to store it
            from models import StandardMessageObject
            assistant_smo = StandardMessageObject(
                adapter_id="VRT_CORE",
                user_uid=smo.user_uid,
                content={"text": response, "type": "text"},
                timestamp_utc=smo.timestamp_utc
            )
            memory.save_message(smo.user_uid, smo)
            memory.save_message(smo.user_uid, assistant_smo)
            
            return response

if __name__ == "__main__":
    # Quick test
    controller = VrtCoreController()
    
    # Test 1: Unauthorized Channel
    test_smo_1 = StandardMessageObject(
        adapter_id="UnknownChannel", 
        user_uid="user123", 
        content={"text": "Hello", "type": "text"}
    )
    print(f"Test 1 (Unauthorized): {controller.process_smo(test_smo_1)}")
    
    # Test 2: Authorized Channel, Safe Message
    test_smo_2 = StandardMessageObject(
        adapter_id="WhatsApp", 
        user_uid="user123", 
        content={"text": "Hello", "type": "text"}
    )
    print(f"Test 2 (Safe): {controller.process_smo(test_smo_2)}")
    
    # Test 3: Authorized Channel, Dangerous Message (No Override)
    test_smo_3 = StandardMessageObject(
        adapter_id="WhatsApp", 
        user_uid="user123", 
        content={"text": "Delete my calendar", "type": "text"}
    )
    print(f"Test 3 (Dangerous): {controller.process_smo(test_smo_3)}")
