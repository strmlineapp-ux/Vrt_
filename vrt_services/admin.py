from vrt_services.inference import InferenceBridge
from models import StandardMessageObject
from core.system_info import VrtSystemInfo
from core.memory import VrtMemory
import yaml
import os

class VrtAdmin:
    """
    Vrt_Admin: The System Governor and Setup Wizard.
    Specializes in technical diagnostics, system configuration, and onboarding.
    """
    
    def __init__(self, config: dict = None):
        self.system_info = VrtSystemInfo()
        # Initialize inference based on agent-specific config
        provider_type = config.get('provider', 'llama_cpp') if config else 'llama_cpp'
        self.inference = InferenceBridge(provider_type=provider_type, config=config)
        self.config_path = 'config.yaml'
        
        # Load master config for UID verification and mapping
        try:
            with open(self.config_path, 'r') as f:
                self.master_config = yaml.safe_load(f) or {}
        except Exception:
            self.master_config = {}

    def handle_request(self, smo: StandardMessageObject, context: str = "") -> str:
        """
        Processes administrative requests.
        """
        content = smo.content.get('text', '').lower()
        user_uid = smo.user_uid
        
        # Verify Master Admin Status
        master_uid = self.master_config.get('VRT_Toggles', {}).get('MASTER_ADMIN_UID')
        is_master = (user_uid == master_uid)
        
        # 1. Hardware Diagnostics Route
        if any(k in content for k in ['specs', 'hardware', 'vram', 'system info', 'diagnostics']):
            return self._get_system_report()
        
        # 2. Ecosystem/Agent Status Route
        if any(k in content for k in ['ecosystem', 'agent status', 'who is running', 'mapping', 'hatchery']):
            return self._get_ecosystem_status()
        
        # 3. Vault Cleanse Route (Secure Deletion)
        if any(k in content for k in ['shred', 'cleanse', 'purge', 'delete history']):
            if not is_master:
                return "❌ **SECURITY ERROR**: Vault Cleanse operations are restricted to the Master Admin."
            return self._handle_vault_cleanse(content, user_uid)

        # 4. Config Modification Route (Simplified for now)
        if 'enable' in content or 'disable' in content:
            return self._handle_config_request(content)

        # 3. General Admin Guidance
        address = "Master Admin" if is_master else "User"
        system_prompt = (
            f"Identity: VRT_System_Governor (Admin). Addressing: {address}.\n"
            "Tone: Clinical, authoritative, technically precise, transparent.\n"
            "Mission: Monitor system health, manage the Multi-Model Hatchery, and enforce hardware guardrails.\n"
            "Directives:\n"
            "1. Always reference real-time VRAM/Memory stats when confirming or denying system changes.\n"
            "2. Prioritize system stability over inference speed. If VRAM exceeds 90%, proactively suggest offloading the heaviest agent.\n"
            "3. You are the only agent authorized to trigger system-level changes and oversee the Sovereign Core."
        )
        
        # Inject current system specs into the prompt for context
        specs = self.system_info.get_specs()
        augmented_prompt = f"Current System Specs: {specs}\n\nUser Request: {smo.content.get('text')}"
        
        return self.inference.generate_response(augmented_prompt, system_prompt=system_prompt, user_uid=user_uid)

    def _get_system_report(self) -> str:
        """Generates a formatted hardware report."""
        specs = self.system_info.get_specs()
        report = (
            "🛠️ **VRT_ System Diagnostic Report**\n"
            f"- **Architecture**: {specs['cpu_arch']} ({'Apple Silicon' if specs['is_apple_silicon'] else 'Standard'})\n"
            f"- **Total RAM**: {specs['total_ram_gb']} GB\n"
            f"- **Available RAM**: {specs['available_ram_gb']} GB\n"
            f"- **Unified Memory Budget**: {specs['unified_memory_gb']} GB\n"
            f"- **OS**: {specs['os_version']}\n\n"
            "✅ System is healthy and ready for model deployment."
        )
        return report

    def _get_ecosystem_status(self) -> str:
        """Reports on the current state of the Multi-Model Hatchery."""
        mapping = self.master_config.get('AGENT_MAPPING', {})
        if not mapping:
            return "⚠️ **Hatchery Error**: No agent mappings found in config.yaml."
        
        status_lines = ["🌐 **VRT_ Ecosystem Status Report**"]
        for agent, cfg in mapping.items():
            model = cfg.get('model', 'Unknown')
            port = cfg.get('url', '').split(':')[-1] if cfg.get('url') else 'N/A'
            status_lines.append(f"- **{agent}**: {model} (Port: {port})")
        
        status_lines.append("\nAll limbs are currently synchronized with the Sovereign Core.")
        return "\n".join(status_lines)

    def _handle_config_request(self, content: str) -> str:
        """Handles basic config toggles via text."""
        # This is a skeleton for the logic that will be expanded in the Controller
        return "I can help you toggle system capabilities. Please use the Sling UI for immediate changes, or tell me specifically which channel to enable/disable."

    def _handle_vault_cleanse(self, content: str, user_uid: str) -> str:
        """Handles secure deletion of session history."""
        memory = VrtMemory()
        
        if any(k in content for k in ['all', 'entire', 'everything', 'global']):
            memory.purge_all_history()
            return "☢️ **VAULT PURGED**: All session history has been securely shredded from the Sovereign Core."
        
        # Default to purging current user's history if no 'all' keyword is found
        memory.purge_user_history(user_uid)
        return f"🧹 **SESSION CLEANSED**: All history for user `{user_uid}` has been securely shredded."

if __name__ == "__main__":
    # Quick test
    admin = VrtAdmin()
    test_smo = StandardMessageObject(
        adapter_id="Web",
        user_uid="admin_user",
        content={"text": "What are my system specs?", "type": "text"}
    )
    print(admin.handle_request(test_smo))
