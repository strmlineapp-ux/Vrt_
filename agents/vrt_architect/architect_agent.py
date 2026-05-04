import subprocess
import os
from pathlib import Path

class VRTArchitectAgent:
    def __init__(self):
        self.base_path = Path(__file__).parent
        self.skills_path = self.base_path / "skills"

    def perform_full_sync(self):
        print("\n🧠 Architect Agent: Initiating Full System Synchronization...")
        
        # 1. Integrity Check
        print("--- Step 1: Dependency Audit ---")
        subprocess.run(["python3", str(self.skills_path / "dependency_sentinel.py")])
        
        # 2. Hardware Mapping
        print("\n--- Step 2: Hardware Discovery ---")
        subprocess.run(["python3", str(self.skills_path / "discovery_skill.py")])
        
        # 3. Knowledge Bundling
        print("\n--- Step 3: Knowledge Aggregation ---")
        subprocess.run(["python3", str(self.skills_path / "sync_manager.py")])
        
        print("\n✅ Architect Agent: System is synchronized and Sovereign.")

if __name__ == "__main__":
    agent = VRTArchitectAgent()
    agent.perform_full_sync()
