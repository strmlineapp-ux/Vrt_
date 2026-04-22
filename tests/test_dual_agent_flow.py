from adapters.web_adapter import simulate_web_request
from core.controller import VrtCoreController
from models import StandardMessageObject

async def test_dual_agent_memory_flow():
    print("--- VRT_ Dual Agent & Memory Flow Test ---")
    
    # We use a unique session ID to test memory
    session_id = "sess_memory_test_001"
    user_uid = "user_001"
    
    # 1. First interaction: Secretary (Establish context)
    print("\nStep 1: Secretary - Establishing Context...")
    input_1 = "My name is the Project Manager and I prefer concise reports."
    response_1 = await simulate_web_request(
        user_input=input_1,
        user_uid=user_uid,
        session_id=session_id
    )
    print(f"Input: {input_1}")
    print(f"Response: {response_1}")
    
    # 2. Second interaction: Writer (Should remember the name/preference)
    print("\nStep 2: Writer - Drafting with Context...")
    input_2 = "Now, draft a short welcome email for a new developer joining the VRT_ project."
    response_2 = await simulate_web_request(
        user_input=input_2,
        user_uid=user_uid,
        session_id=session_id
    )
    print(f"Input: {input_2}")
    print(f"Response: {response_2}")
    
    # 3. Third interaction: Secretary (Should remember the context)
    print("\nStep 3: Secretary - Verifying Memory...")
    input_3 = "Do you remember who I am?"
    response_3 = await simulate_web_request(
        user_input=input_3,
        user_uid=user_uid,
        session_id=session_id
    )
    print(f"Input: {input_3}")
    print(f"Response: {response_3}")

import asyncio

if __name__ == "__main__":
    asyncio.run(test_dual_agent_memory_flow())
