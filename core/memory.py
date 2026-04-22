import sqlite3
import os
import yaml
from typing import List, Dict, Any
from models import StandardMessageObject
from cryptography.fernet import Fernet
import base64
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

class VrtMemory:
    """
    The Vault: Sovereign Persistence Layer.
    Uses SQLite to store long-term conversational history, ensuring agents
    maintain continuity across system reboots.
    """
    
    def __init__(self, db_path: str = 'vault/memory/vrt_sessions.db', max_window: int = 10):
        self.db_path = db_path
        self.max_window = max_window
        
        # Load Master Key for Encryption
        try:
            with open('config.yaml', 'r') as f:
                config = yaml.safe_load(f)
                master_key = config.get('VRT_MASTER_KEY', 'default-fallback-key-32-chars-!!')
        except Exception:
            master_key = 'default-fallback-key-32-chars-!!'
        
        # Derive a 32-byte key for Fernet
        salt = b'vrt_sovereign_salt' # Fixed salt for local persistence
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(master_key.encode()))
        self.cipher = Fernet(key)
        
        # Ensure directory exists
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Initializes the SQLite schema for session storage."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_uid TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_user_uid ON messages(user_uid)")
            conn.commit()


    def save_message(self, user_uid: str, smo: StandardMessageObject):
        """
        Saves a Standard Message Object to the SQLite Vault.
        """
        role = "user" if smo.adapter_id != "VRT_CORE" else "assistant"
        content = smo.content.get('text', '')
        
        # Encrypt content before saving
        encrypted_content = self.cipher.encrypt(content.encode()).decode()
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO messages (user_uid, role, content) VALUES (?, ?, ?)",
                (user_uid, role, encrypted_content)
            )
            conn.commit()

    def get_history(self, user_uid: str, limit: int = None) -> List[Dict[str, Any]]:
        """
        Retrieves the conversation history for a user from the Vault.
        """
        if limit is None:
            limit = self.max_window
            
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                "SELECT role, content, timestamp FROM messages WHERE user_uid = ? ORDER BY id DESC LIMIT ?",
                (user_uid, limit)
            )
            
            rows = []
            for row in cursor.fetchall():
                # Decrypt content
                try:
                    decrypted_content = self.cipher.decrypt(row['content'].encode()).decode()
                except Exception:
                    decrypted_content = "[Decryption Error]"
                
                rows.append({
                    'role': row['role'],
                    'content': decrypted_content,
                    'timestamp': row['timestamp']
                })
            
            return rows[::-1]

    def format_context(self, user_uid: str) -> str:
        """
        Formats the history into a string that can be injected into the LLM prompt.
        """
        history = self.get_history(user_uid)
        if not history:
            return "No previous context available."
            
        context_lines = []
        for msg in history:
            role = "User" if msg['role'] == "user" else "VRT_Agent"
            context_lines.append(f"{role}: {msg['content']}")
            
        return "\n".join(context_lines)

    def purge_user_history(self, user_uid: str):
        """Securely deletes all history for a specific user."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM messages WHERE user_uid = ?", (user_uid,))
            conn.commit()

    def purge_all_history(self):
        """Wipes the entire Vault."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM messages")
            conn.commit()

if __name__ == "__main__":
    # Quick test
    memory = VrtMemory()
    test_smo = StandardMessageObject(
        adapter_id="Web",
        user_uid="user_1",
        content={"text": "Hello, I am the Project Manager.", "type": "text"}
    )
    
    memory.save_message("user_1", test_smo)
    print(f"Context for user_1:\n{memory.format_context('user_1')}")
