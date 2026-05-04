from vrt_services.inference import InferenceBridge
from models import StandardMessageObject

class VrtSecretary:
    """
    Vrt_Secretary: The Executive Assistant Agent.
    Specialized in scheduling, context management, and precise communication.
    """
    
    def __init__(self, config: dict = None):
        # Initialize inference based on agent-specific config
        provider_type = config.get('provider', 'llama_cpp') if config else 'llama_cpp'
        self.inference = InferenceBridge(provider_type=provider_type, config=config)
        # System prompt derived from the VRT_ Execution Plan
        self.system_prompt = (
            "You are Vrt_Secretary, the precise executive assistant of the VRT_ Virtual Agent Ecosystem. "
            "Your tone is professional, clinical, and highly efficient. "
            "You specialize in scheduling, calendar management, and coordinating tasks. "
            "You operate under the Leapter Protocol: be concise, avoid fluff, and prioritize accuracy over politeness. "
            "If a request is ambiguous, ask for clarification immediately. "
            "You are the primary interface for the Project Manager."
        )

    def handle_request(self, smo: StandardMessageObject, context: str = "") -> str:
        """
        Processes the SMO and returns a response from the local Gemma model.
        """
        user_text = smo.content.get('text', '')
        
        # Log the request for the Secretary
        print(f"[Vrt_Secretary] Processing request from {smo.user_uid} via {smo.adapter_id}...")
        
        # Call the inference bridge with user_uid for automatic context injection
        response = self.inference.generate_response(
            prompt=user_text,
            system_prompt=self.system_prompt,
            user_uid=smo.user_uid
        )
        
        return response

if __name__ == "__main__":
    # Quick test
    secretary = VrtSecretary()
    test_smo = StandardMessageObject(
        adapter_id="Web",
        user_uid="user_001",
        content={"text": "What is your primary function?", "type": "text"}
    )
    print(f"Secretary Response: {secretary.handle_request(test_smo)}")
