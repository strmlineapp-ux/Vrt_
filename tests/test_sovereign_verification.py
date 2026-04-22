
import asyncio
import os
import shutil
from models import StandardMessageObject
from core.controller import VrtCoreController
from core.memory import VrtMemory

async def test_multi_user_isolation():
    print("Testing Multi-User Memory Isolation...")
    
    # Setup: Clear vault to ensure a clean state
    vault_path = 'vault/sessions'
    if os.path.exists(vault_path):
        shutil.rmtree(vault_path)
    os.makedirs(vault_path, exist_ok=True)
    
    controller = VrtCoreController()
    
    # User A: Alice
    smo_a1 = StandardMessageObject(
        adapter_id="Web",
        user_uid="user_alice",
        content={"text": "My name is Alice and I love Glacier Mint.", "type": "text"},
        metadata={}
    )
    
    # User B: Bob
    smo_b1 = StandardMessageObject(
        adapter_id="Web",
        user_uid="user_bob",
        content={"text": "My name is Bob and I love Copper Ember.", "type": "text"},
        metadata={}
    )
    
    # Process initial messages
    await controller.process_smo(smo_a1)
    await controller.process_smo(smo_b1)
    
    # Now ask both who they are
    smo_a2 = StandardMessageObject(
        adapter_id="Web",
        user_uid="user_alice",
        content={"text": "What is my name?", "type": "text"},
        metadata={}
    )
    
    smo_b2 = StandardMessageObject(
        adapter_id="Web",
        user_uid="user_bob",
        content={"text": "What is my name?", "type": "text"},
        metadata={}
    )
    
    resp_a = await controller.process_smo(smo_a2)
    resp_b = await controller.process_smo(smo_b2)
    
    print(f"Alice Response: {resp_a}")
    print(f"Bob Response: {resp_b}")
    
    assert "Alice" in resp_a, "User A should remember they are Alice"
    assert "Bob" in resp_b, "User B should remember they are Bob"
    assert "Bob" not in resp_a, "User A should NOT know about Bob"
    assert "Alice" not in resp_b, "User B should NOT know about Alice"
    print("✅ Multi-User Isolation Verified.")

async def test_concurrency_lock():
    print("\nTesting Concurrency Lock...")
    controller = VrtCoreController()
    
    # Create a batch of requests for different users
    requests = []
    for i in range(5):
        smo = StandardMessageObject(
            adapter_id="Web",
            user_uid=f"user_{i}",
            content={"text": f"Concurrent request {i}", "type": "text"},
            metadata={}
        )
        requests.append(controller.process_smo(smo))
    
    # Execute all concurrently
    try:
        results = await asyncio.gather(*requests)
        print(f"Processed {len(results)} concurrent requests successfully.")
        print("✅ Concurrency Lock Verified (No crashes).")
    except Exception as e:
        print(f"❌ Concurrency Test Failed: {e}")
        raise e

async def main():
    try:
        await test_multi_user_isolation()
        await test_concurrency_lock()
        print("\n🚀 ALL SOVEREIGN VERIFICATIONS PASSED")
    except AssertionError as e:
        print(f"\n❌ Verification Failed: {e}")
    except Exception as e:
        print(f"\n❌ Unexpected Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
