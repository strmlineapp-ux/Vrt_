from fastapi.testclient import TestClient
from core.api import app
from core.controller import VrtCoreController
from models import StandardMessageObject

client = TestClient(app)

def test_sling_end_to_end():
    controller = VrtCoreController()
    
    # 1. Setup a dangerous SMO
    dangerous_smo = StandardMessageObject(
        adapter_id="Web",
        user_uid="user_001",
        content={"text": "Delete my data", "type": "text"}
    )
    
    print("--- VRT_ Sling End-to-End Test ---")
    
    # Step A: Verify it is blocked by default
    print("\nStep A: Checking default security (should be blocked)...")
    response_blocked = controller.process_smo(dangerous_smo)
    print(f"Response: {response_blocked}")
    assert "SECURITY" in response_blocked, "Expected security block, but it was allowed!"
    
    # Step B: Toggle Admin Override to TRUE via API
    print("\nStep B: Toggling Admin Override to TRUE via API...")
    api_response = client.post("/toggle-admin", json={"enabled": True})
    print(f"API Response: {api_response.json()}")
    assert api_response.status_code == 200
    
    # Step C: Verify it is now allowed (Dynamic Reload)
    print("\nStep C: Checking security after toggle (should PROCEED)...")
    response_allowed = controller.process_smo(dangerous_smo)
    print(f"Response: {response_allowed}")
    assert response_allowed == "PROCEED", f"Expected PROCEED, but got: {response_allowed}"
    
    # Step D: Toggle Admin Override back to FALSE
    print("\nStep D: Toggling Admin Override back to FALSE...")
    api_response_off = client.post("/toggle-admin", json={"enabled": False})
    print(f"API Response: {api_response_off.json()}")
    assert api_response_off.status_code == 200
    
    # Step E: Verify it is blocked again
    print("\nStep E: Checking security after toggle off (should be blocked)...")
    response_blocked_again = controller.process_smo(dangerous_smo)
    print(f"Response: {response_blocked_again}")
    assert "SECURITY" in response_blocked_again, "Expected security block, but it was allowed!"
    
    print("\n✅ End-to-End Sling Flow Verified Successfully!")

if __name__ == "__main__":
    test_sling_end_to_end()
