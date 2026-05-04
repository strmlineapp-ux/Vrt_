import os
import ast
import subprocess
import sys
from importlib.metadata import distributions

class DependencySentinel:
    def __init__(self, project_root="."):
        self.root = os.path.abspath(project_root)
        self.venv_pip = os.path.join(sys.prefix, 'bin', 'pip')
        self.std_lib = {
            "os", "sys", "ast", "subprocess", "socket", "typing", "json", "yaml", 
            "time", "logging", "pathlib", "importlib", "traceback", "select", "abc"
        }

    def get_local_modules(self):
        """Identifies top-level folders/files in the project to avoid PIP-ing them."""
        return {name for name in os.listdir(self.root) 
                if os.path.isdir(os.path.join(self.root, name)) 
                or name.endswith(".py")}

    def get_imported_modules(self):
        imports = set()
        for root, dirs, files in os.walk(self.root):
            if any(part in root for part in [".venv", "__pycache__", ".git", "agents"]):
                continue
            for file in files:
                if file.endswith(".py"):
                    try:
                        with open(os.path.join(root, file), "r", encoding="utf-8") as f:
                            tree = ast.parse(f.read())
                            for node in ast.walk(tree):
                                if isinstance(node, ast.Import):
                                    for n in node.names:
                                        imports.add(n.name.split('.')[0])
                                elif isinstance(node, ast.ImportFrom):
                                    if node.module:
                                        imports.add(node.module.split('.')[0])
                    except:
                        continue
        return imports

    def check_and_fix(self):
        print("\n🛡️ Architect: Auditing Dependency Integrity...")
        needed = self.get_imported_modules()
        installed = {dist.metadata['Name'].lower().replace("-", "_") for dist in distributions()}
        local_modules = self.get_local_modules()
        
        missing = []
        for lib in needed:
            lib_clean = lib.lower().replace("-", "_")
            # ONLY install if it's not standard lib, not already installed, AND not a local folder
            if (lib_clean not in self.std_lib and 
                lib_clean not in installed and 
                lib not in local_modules):
                missing.append(lib)
        
        if not missing:
            print("✅ Sentinel: All external dependencies verified. Local modules ignored.")
            return

        for lib in missing:
            print(f"🔧 Sentinel: Installing missing external library '{lib}'...")
            try:
                subprocess.check_call([self.venv_pip, "install", lib])
            except:
                print(f"❌ Sentinel: Critical failure on '{lib}'.")

if __name__ == "__main__":
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../.."))
    sentinel = DependencySentinel(project_root=project_root)
    sentinel.check_and_fix()
