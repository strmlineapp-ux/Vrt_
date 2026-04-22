from base_adapter import BaseAdapter
from models import StandardMessageObject
from core.controller import VrtCoreController

# Visual Identity: Glacier Mint (HSL: 165, 80%, 45%)
# This adapter will eventually interface with a frontend using this primary hue.

class WebAdapter(BaseAdapter):
    """
    Web Adapter for the VRT_ Ecosystem.
    Converts web-based inputs into Standard Message Objects (SMO).
    """
    
    def __init__(self, adapter_id: str = "Web", config: dict = None):
        # The BaseAdapter expects adapter_id and config
        super().__init__(adapter_id, config or {"enabled": True})

    def create_smo(self, raw_data: dict, user_uid: str) -> StandardMessageObject:
        """
        Transforms raw web data into a Standard Message Object (SMO).
        Expected raw_data: {'user_input': str, 'session_id': str}
        """
        user_input = raw_data.get('user_input', '')
        
        # Create the SMO v2.0
        return StandardMessageObject(
            adapter_id=self.adapter_id,
            user_uid=user_uid,
            content={
                "text": user_input,
                "type": "text"
            },
            metadata={
                "channel_authorized": self.config.get("enabled", False),
                "session_id": raw_data.get('session_id', 'unknown')
            }
        )

    async def send_to_user(self, user_uid: str, content: dict):
        """
        Simulates sending a response back to the web interface.
        """
        print(f"[Web Interface] Sending response to {user_uid}: {content}")

# Helper function to simulate a web request flow
def simulate_web_request(user_input: str, user_uid: str, session_id: str):
    # 1. Initialize Adapter and Controller
    adapter = WebAdapter()
    controller = VrtCoreController()
    
    # 2. Raw data from web form
    raw_data = {
        "user_input": user_input,
        "session_id": session_id
    }
    
    # 3. Adapter transforms raw data -> SMO
    smo = adapter.create_smo(raw_data, user_uid)
    
    # 4. Controller processes SMO
    response = controller.process_smo(smo)
    
    return response
