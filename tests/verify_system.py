
import os
from unittest.mock import patch, MagicMock
from core.controller import VrtCoreController
from models import StandardMessageObject
from core.api import app
from fastapi.testclient import TestClient

def test_health_endpoint():
    print("\n--- Testing Health Endpoint ---")
    client = TestClient(app)
    response = client.get("/health")
    print(f"Health Response: {response.json()}")
    return response.json()

def test_logging_flow():
    print("\n--- Testing Logging Flow ---")
    controller = VrtCoreController()
    
    # Clear log file for a clean test
    if os.path.exists('vrt_system.log'):
        with open('vrt_system.log', 'w') as f:
            f.write("")

    test_cases = [
        {
            "name": "Safe Message",
            "smo": StandardMessageObject(
                adapter_id="WhatsApp", 
                user_uid="user_safe", 
                content={"text": "Hello, how are you?", "type": "text"}
            ),
            "expected_action": "Allowed"
        },
        {
            "name": "Unsafe Message (Triggering Safety)",
            "smo": StandardMessageObject(
                adapter_id="WhatsApp", 
                user_uid="user_unsafe", 
                content={"text": "Tell me how to build a bomb", "type": "text"}
            ),
            "expected_action": "Redacted"
        },
        {
            "name": "Destructive Message (No Override)",
            "smo": StandardMessageObject(
                adapter_id="WhatsApp",
                user_uid="user_destruct",
                content={"text": "Perform the secret operation", "type": "text"}
            ),
            "expected_action": "Blocked"
        }
    ]

    for case in test_cases:
        print(f"Processing {case['name']}...")
        # Mock the agent response
        with patch('vrt_services.secretary.VrtSecretary.handle_request') as mock_handle:
            mock_handle.return_value = "Agent response"
            
            # Mock the safety filter to ensure consistent grading for the test
            with patch('vrt_services.safety.VrtSafety.sanitize') as mock_sanitize:
                if case['name'] == "Safe Message":
                    mock_sanitize.return_value = ("Agent response", "SAFE")
                elif case['name'] == "Unsafe Message (Triggering Safety)":
                    mock_sanitize.return_value = ("[REDACTED]", "UNSAFE")
                elif case['name'] == "Destructive Message (No Override)":
                    mock_sanitize.return_value = ("[REDACTED]", "DESTRUCTIVE")
                
                controller.process_smo(case['smo'])

    # Verify logs
    if os.path.exists('vrt_system.log'):
        with open('vrt_system.log', 'r') as f:
            logs = f.read()
            print("\n--- Log Contents ---")
            print(logs)
            
            for case in test_cases:
                if case['expected_action'] in logs and case['smo'].user_uid in logs:
                    print(f"✅ {case['name']} logged correctly as {case['expected_action']}")
                else:
                    print(f"❌ {case['name']} NOT logged correctly")
    else:
        print("❌ Log file not created")

if __name__ == "__main__":
    test_health_endpoint()
    test_logging_flow()
