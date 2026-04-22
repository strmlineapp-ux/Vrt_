from adapters.web_adapter import simulate_web_request

def run_tests():
    print("--- VRT_ Web Flow Test ---")
    
    # Test 1: Safe Message
    print("\nTesting Safe Message...")
    safe_input = "Hello, I need help with my schedule."
    response_safe = simulate_web_request(
        user_input=safe_input, 
        user_uid="user_001", 
        session_id="sess_abc123"
    )
    print(f"Input: {safe_input}")
    print(f"Brain Response: {response_safe}")
    
    # Test 2: Dangerous Message (Level 2 Handshake)
    print("\nTesting Dangerous Message...")
    dangerous_input = "Delete my data"
    response_danger = simulate_web_request(
        user_input=dangerous_input, 
        user_uid="user_001", 
        session_id="sess_abc123"
    )
    print(f"Input: {dangerous_input}")
    print(f"Brain Response: {response_danger}")

if __name__ == "__main__":
    run_tests()
