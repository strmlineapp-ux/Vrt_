import sqlite3
import os
from core.memory import VrtMemory
from models import StandardMessageObject

def test_vault_security():
    print("🚀 Starting Vault Security Verification...")
    
    # Initialize Memory
    memory = VrtMemory()
    db_path = memory.db_path
    
    # 1. Test Encryption at Rest
    print("\n--- Testing Encryption at Rest ---")
    user_id = "security_test_user"
    test_smo = StandardMessageObject(
        adapter_id="Web",
        user_uid=user_id,
        content={"text": "This is a secret message that should be encrypted.", "type": "text"}
    )
    
    memory.save_message(user_id, test_smo)
    
    # Check raw DB content
    with sqlite3.connect(db_path) as conn:
        cursor = conn.execute("SELECT content FROM messages WHERE user_uid = ? ORDER BY id DESC LIMIT 1", (user_id,))
        row = cursor.fetchone()
        raw_content = row[0]
        
    if raw_content != "This is a secret message that should be encrypted.":
        print(f"✅ SUCCESS: Content is encrypted in DB. Raw: {raw_content[:20]}...")
    else:
        print(f"❌ FAILURE: Content is stored in plaintext!")
        return

    # 2. Test Decryption on Retrieval
    print("\n--- Testing Decryption ---")
    history = memory.get_history(user_id)
    if history and history[0]['content'] == "This is a secret message that should be encrypted.":
        print("✅ SUCCESS: Content decrypted correctly upon retrieval.")
    else:
        print(f"❌ FAILURE: Decryption failed. Got: {history[0]['content'] if history else 'None'}")
        return

    # 3. Test User-Specific Purge
    print("\n--- Testing User-Specific Purge ---")
    memory.purge_user_history(user_id)
    
    with sqlite3.connect(db_path) as conn:
        cursor = conn.execute("SELECT count(*) FROM messages WHERE user_uid = ?", (user_id,))
        count = cursor.fetchone()[0]
        
    if count == 0:
        print(f"✅ SUCCESS: User {user_id} history purged.")
    else:
        print(f"❌ FAILURE: User history still exists. Count: {count}")
        return

    # 4. Test Global Purge
    print("\n--- Testing Global Purge ---")
    # Add some data first
    memory.save_message("user_a", test_smo)
    memory.save_message("user_b", test_smo)
    
    memory.purge_all_history()
    
    with sqlite3.connect(db_path) as conn:
        cursor = conn.execute("SELECT count(*) FROM messages")
        count = cursor.fetchone()[0]
        
    if count == 0:
        print("✅ SUCCESS: Global vault purged.")
    else:
        print(f"❌ FAILURE: Global purge failed. Count: {count}")
        return

    print("\n✨ ALL VAULT SECURITY TESTS PASSED ✨")

if __name__ == "__main__":
    test_vault_security()
