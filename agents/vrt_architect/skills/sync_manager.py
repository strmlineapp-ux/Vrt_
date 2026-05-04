import os
import json
import hashlib
import subprocess
from pathlib import Path
from datetime import datetime

class SyncManager:
    def __init__(self, project_root="."):
        self.root = Path(project_root).resolve()
        
        # SOVEREIGN PATHS
        self.skills_base = Path("/Users/bresende/Skills")
        self.temp_dir = self.skills_base / "_temp"
        self.registry_path = self.skills_base / "registry.json"
        
        # Manifest formatting per NotebookLM requirements
        self.export_path = self.temp_dir / "agents_and_skills_manifest.txt"
        
        # Ensure external staging area exists
        self.temp_dir.mkdir(parents=True, exist_ok=True)

    def get_file_hash(self, path):
        """Generates MD5 fingerprint for registry tracking."""
        with open(path, "rb") as f:
            return hashlib.md5(f.read()).hexdigest()

    def upload_via_mcp(self):
        """
        Invokes the Model Context Protocol (MCP) to bridge the local manifest 
        to the 'Skills_n_Agents' notebook on NotebookLM.
        """
        print(f"🚀 MCP: Initiating automated upload to NotebookLM...")
        try:
            # Executes the MCP upload command for the specific notebook
            result = subprocess.run(
                ["mcp", "notebooklm", "upload", 
                 "--notebook", "Skills_n_Agents", 
                 "--source", str(self.export_path)],
                capture_output=True, text=True, check=True
            )
            print(f"✅ MCP: Upload to 'Skills_n_Agents' confirmed.")
            return True
        except Exception as e:
            print(f"❌ MCP Bridge Failure: {e}")
            return False

    def execute_sovereign_sync(self):
        print(f"🔄 Sync-Manager: Running Sovereign Sync & MCP Automation...")
        
        if not self.registry_path.exists():
            print(f"❌ Error: Registry not found at {self.registry_path}")
            return

        with open(self.registry_path, "r") as f:
            registry = json.load(f)

        manifest_data = []
        agents_dir = self.root / "agents"
        
        # 1. Scan and Format
        for root, _, files in os.walk(agents_dir):
            if "__pycache__" in root: continue
            for file in files:
                if file.endswith((".py", ".md")):
                    file_path = Path(root) / file
                    file_hash = self.get_file_hash(file_path)
                    
                    # Sovereign Manifest Formatting Protocol
                    manifest_data.append(f"\n=== AGENT_SKILL_ID: {file} ===\n")
                    manifest_data.append(f"FINGERPRINT: {file_hash}\n")
                    manifest_data.append("-" * 40 + "\n")
                    with open(file_path, "r", encoding="utf-8") as f:
                        manifest_data.append(f.read())
                    manifest_data.append("\n" + "=" * 40 + "\n")
                    
                    # Update internal tracking
                    category = "agents" if file.endswith(".md") else "skills"
                    key = file.replace(".py", "") if category == "skills" else file
                    registry[category][key] = file_hash

        # 2. Export to Staging
        with open(self.export_path, "w", encoding="utf-8") as f:
            f.writelines(manifest_data)
        
        # 3. Automated MCP Handshake
        if self.upload_via_mcp():
            # 4. Finalize: Update Registry & Purge Temp
            registry["last_sync"] = datetime.now().isoformat()
            with open(self.registry_path, "w", encoding="utf-8") as f:
                json.dump(registry, f, indent=2)
            
            os.remove(self.export_path)
            print(f"🧹 Cleanup: Staging file purged. Registry updated successfully.")
        else:
            print(f"⚠️ Process Aborted: Staging file retained in _temp for manual recovery.")

if __name__ == "__main__":
    # Context detection for Vrt_ root
    root_context = Path(__file__).parent.parent.parent.parent
    manager = SyncManager(project_root=root_context)
    manager.execute_sovereign_sync()
