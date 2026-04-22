from base_adapter import BaseAdapter
from models import StandardMessageObject

class WhatsAppAdapter(BaseAdapter):
    """
    WhatsApp Adapter for the VRT_ Ecosystem.
    Handles JSON payloads from the Sovereign Node.js bridge (Baileys).
    """
    
    def __init__(self, config: dict = None):
        super().__init__(adapter_id="WhatsApp", config=config)

    def create_smo(self, raw_data: dict, user_uid: str) -> StandardMessageObject:
        """
        Transforms JSON bridge data into a Standard Message Object (SMO).
        Expected raw_data format: {"text": "message content", ...}
        """
        # The bridge provides the text content; user_uid is passed separately from the webhook
        text = raw_data.get('text', '')
        
        return StandardMessageObject(
            adapter_id=self.adapter_id,
            user_uid=user_uid,
            content={"text": text, "type": "text"},
            metadata={"platform": "whatsapp", "bridge": "baileys"}
        )
