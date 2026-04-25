import os
import yaml
from typing import List, Dict, Any
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, DateTime, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from models import StandardMessageObject
from cryptography.fernet import Fernet
import base64
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

Base = declarative_base()

class Message(Base):
    __tablename__ = 'messages'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_uid = Column(String, nullable=False, index=True)
    role = Column(String, nullable=False)
    content = Column(String, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)

class VrtMemory:
    """
    The Vault: Sovereign Persistence Layer.
    Uses SQLAlchemy to support both local SQLite and remote PostgreSQL.
    """
    
    def __init__(self, db_url: str = None, max_window: int = 10):
        # Load config for DB URL and Master Key
        try:
            with open('config.yaml', 'r') as f:
                config = yaml.safe_load(f) or {}
                db_url = db_url or config.get('DATABASE_URL', 'sqlite:///vault/memory/vrt_sessions.db')
                master_key = config.get('VRT_MASTER_KEY', 'default-fallback-key-32-chars-!!')
        except Exception:
            db_url = db_url or 'sqlite:///vault/memory/vrt_sessions.db'
            master_key = 'default-fallback-key-32-chars-!!'

        self.db_url = db_url
        self.max_window = max_window
        
        # Derive a 32-byte key for Fernet
        salt = b'vrt_sovereign_salt'
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(master_key.encode()))
        self.cipher = Fernet(key)
        
        # Ensure directory exists for SQLite
        if self.db_url.startswith('sqlite'):
            path = self.db_url.replace('sqlite:///', '')
            os.makedirs(os.path.dirname(path), exist_ok=True)
        
        self._init_db()

    def _init_db(self):
        """Initializes the database schema using SQLAlchemy."""
        if self.db_url.startswith('postgresql'):
            self._ensure_postgres_db_exists()
            
        self.engine = create_engine(self.db_url)
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def _ensure_postgres_db_exists(self):
        """Ensures the PostgreSQL database exists before connecting."""
        try:
            from sqlalchemy.engine import make_url
            url = make_url(self.db_url)
            db_name = url.database
            
            if not db_name:
                return

            # Connect to 'postgres' default db to create the target db
            admin_url = url.set(database='postgres')
            admin_engine = create_engine(admin_url)
            
            with admin_engine.connect().execution_options(isolation_level="AUTOCOMMIT") as conn:
                # Check if db exists
                result = conn.execute(text(f"SELECT 1 FROM pg_database WHERE datname = '{db_name}'"))
                if not result.fetchone():
                    conn.execute(text(f"CREATE DATABASE {db_name}"))
        except Exception as e:
            # We log this as a warning because the DB might already exist or
            # the user might not have permission to create DBs (which is fine if it already exists)
            print(f"VrtMemory: Postgres DB check/creation notice: {e}")


    def save_message(self, user_uid: str, smo: StandardMessageObject):
        """
        Saves a Standard Message Object to the Vault.
        """
        role = "user" if smo.adapter_id != "VRT_CORE" else "assistant"
        content = smo.content.get('text', '')
        
        # Encrypt content before saving
        encrypted_content = self.cipher.encrypt(content.encode()).decode()
        
        session = self.Session()
        try:
            new_msg = Message(user_uid=user_uid, role=role, content=encrypted_content)
            session.add(new_msg)
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def get_history(self, user_uid: str, limit: int = None) -> List[Dict[str, Any]]:
        """
        Retrieves the conversation history for a user from the Vault.
        """
        if limit is None:
            limit = self.max_window
            
        session = self.Session()
        try:
            messages = session.query(Message).filter(Message.user_uid == user_uid)\
                .order_by(Message.id.desc()).limit(limit).all()
            
            rows = []
            for msg in messages:
                # Decrypt content
                try:
                    decrypted_content = self.cipher.decrypt(msg.content.encode()).decode()
                except Exception:
                    decrypted_content = "[Decryption Error]"
                
                rows.append({
                    'role': msg.role,
                    'content': decrypted_content,
                    'timestamp': msg.timestamp
                })
            
            return rows[::-1]
        finally:
            session.close()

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
        session = self.Session()
        try:
            session.query(Message).filter(Message.user_uid == user_uid).delete()
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def purge_all_history(self):
        """Wipes the entire Vault."""
        session = self.Session()
        try:
            session.query(Message).delete()
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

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
