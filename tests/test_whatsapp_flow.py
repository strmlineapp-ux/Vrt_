
import httpx
import asyncio
from core.api import app
from fastapi.testclient import TestClient

async def test_whatsapp_webhook():
    print("\n--- Testing WhatsApp Webhook Flow ---")
    client = TestClient(app)
    
    # Test Case 1: Valid Request
    print("Testing Valid Request...")
    payload = {
        "From": "whatsapp:+1234567890",
        "Body": "Hello VRT, I need a professional email draft."
    }
    response = client.post("/webhooks/whatsapp", data=payload)
    print(f"Status: {response.status_code}")
    print(f"Response Body: {response.text}")
    
    if response.status_code == 200 and "<Response><Message>" in response.text:
        print("✅ Valid Request handled correctly.")
    else:
        print("❌ Valid Request failed.")

    # Test Case 2: Missing Body
    print("\nTesting Missing Body...")
    payload_missing = {
        "From": "whatsapp:+1234567890"
    }
    response = client.post("/webhooks/whatsapp", data=payload_missing)
    print(f"Status: {response.status_code}")
    if response.status_code == 400:
        print("✅ Missing Body handled correctly (400).")
    else:
        print(f"❌ Missing Body failed with status {response.status_code}")

    # Test Case 3: Channel Disabled
    print("\nTesting Disabled Channel...")
    # Temporarily disable WhatsApp in config.yaml
    import yaml
    with open('config.yaml', 'r') as f:
        config = yaml.safe_load(f)
    
    original_status = config['VRT_Toggles']['CHANNELS'].get('WhatsApp', True)
    config['VRT_Toggles']['CHANNELS']['WhatsApp'] = False
    
    with open('config.yaml', 'w') as f:
        yaml.dump(config, f)
        
    response = client.post("/webhooks/whatsapp", data=payload)
    print(f"Status: {response.status_code}")
    if response.status_code == 403:
        print("✅ Disabled Channel handled correctly (403).")
    else:
        print(f"❌ Disabled Channel failed with status {response.status_code}")
        
    # Restore config
    config['VRT_Toggles']['CHANNELS']['WhatsApp'] = original_status
    with open('config.yaml', 'w') as f:
        yaml.dump(config, f)

if __name__ == "__main__":
    asyncio.run(test_whatsapp_webhook())
