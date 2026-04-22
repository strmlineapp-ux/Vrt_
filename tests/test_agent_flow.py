from adapters.web_adapter import simulate_web_request
from core.controller import VrtCoreController
from models import StandardMessageObject

def test_full_agent_flow():
    print("--- VRT_ End-to-End Agent Flow Test ---")
    
    # 1. Test Authorized Request to Secretary
    print("\nTesting Authorized Request to Vrt_Secretary...")
    user_input = "Hello Secretary, please summarize my current status."
    user_uid = "user_001"
    session_id = "sess_agent_test"
    
    # We use the simulate_web_request helper which goes:
    # WebAdapter -> VrtCoreController -> VrtSecretary -> InferenceBridge -> Llama-Server
    response = simulate_web_request(
        user_input=user_input, 
        user_uid=user_uid, 
        session_id=session_id
    )
    
    print(f"Input: {user_input}")
    print(f"Final Response: {response}")
    
    # Note: If llama-server is not running, we expect an 'Inference Error' 
    # but the flow should still reach the bridge.
    if "Inference Error" in response:
        print("\n⚠️  Flow reached the bridge, but llama-server is not running on port 8080.")
    elif "SECURITY" in response:
        print("\n❌ Flow was blocked by security (unexpected for this input).")
    else:
        print("\n✅ Flow successfully reached the agent and returned a response!")

if __name__ == "__main__":
    test_full_agent_flow()
