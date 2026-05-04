from vrt_services.inference import InferenceBridge
from models import StandardMessageObject

class VrtWriter:
    """
    Vrt_Writer: The Creative & Immersive Agent.
    Specializes in long-form content, emails, and documentation.
    Represents the 'Copper Ember' side of the VRT_ dual-theme logic.
    """
    
    def __init__(self, config: dict = None):
        # Initialize inference based on agent-specific config
        provider_type = config.get('provider', 'llama_cpp') if config else 'llama_cpp'
        self.inference = InferenceBridge(provider_type=provider_type, config=config)
        # System prompt derived from the VRT_ Execution Plan
        self.system_prompt = (
            "You are Vrt_Writer, the creative and immersive content architect of the VRT_ Ecosystem. "
            "Your tone is evocative, sophisticated, and rich. You use the 'Copper Ember' aesthetic: "
            "deep, warm, and authoritative. "
            "You specialize in drafting high-impact emails, detailed reports, and immersive documentation. "
            "Unlike the Secretary, you are encouraged to be descriptive and expansive in your drafts. "
            "Your goal is to transform raw ideas into polished, professional, and compelling narratives."
        )

    def handle_request(self, smo: StandardMessageObject, context: str = "") -> str:
        """
        Processes the SMO and returns a response from the local Gemma model.
        """
        user_text = smo.content.get('text', '')
        
        # Log the request for the Writer
        print(f"[Vrt_Writer] Drafting content for {smo.user_uid} via {smo.adapter_id}...")
        
        # Call the inference bridge with user_uid for automatic context injection
        response = self.inference.generate_response(
            prompt=user_text,
            system_prompt=self.system_prompt,
            user_uid=smo.user_uid
        )
        
        return response

if __name__ == "__main__":
    # Quick test
    writer = VrtWriter()
    test_smo = StandardMessageObject(
        adapter_id="Web",
        user_uid="user_001",
        content={"text": "Draft a welcome email for a new client.", "type": "text"}
    )
    print(f"Writer Response: {writer.handle_request(test_smo)}")
