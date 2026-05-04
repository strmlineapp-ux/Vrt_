import os
import subprocess
import shutil
import psutil
import urllib.request
import json
from typing import Dict, Any, Optional, List

def find_binary(binary_name: str) -> Optional[str]:
    """
    Finds a binary in the system PATH or common macOS absolute paths.
    Returns the absolute path if found, otherwise None.
    """
    # 1. Check system PATH
    path = shutil.which(binary_name)
    if path:
        return path

    # 2. Check common macOS absolute paths for Sovereign installations
    common_paths = [
        "/usr/local/bin",
        "/opt/homebrew/bin",
        "/usr/bin",
        "/bin",
        os.path.expanduser("~/bin"),
        os.path.expanduser("~/.local/bin"),
    ]
    
    for p in common_paths:
        full_path = os.path.join(p, binary_name)
        if os.path.exists(full_path) and os.access(full_path, os.X_OK):
            return full_path
            
    return None

def get_engine_status() -> Dict[str, str]:
    """
    Checks the status of required inference engines.
    Returns a dictionary mapping engine name to status ('installed', 'running', or 'missing').
    """
    engines = {
        "ollama": "ollama",
        "llama_cpp": "llama-server",
        "omlx": "omlx",
    }

    status = {}
    for key, binary in engines.items():
        if find_binary(binary):
            # oMLX may be installed but not running - check if port 8080 responds
            if key == "omlx":
                try:
                    import urllib.request
                    urllib.request.urlopen("http://127.0.0.1:8080/health", timeout=2)
                    status[key] = "running"
                except Exception:
                    status[key] = "installed"  # installed but not serving
            else:
                status[key] = "installed"
        else:
            status[key] = "missing"

    return status

def get_binary_version(binary_name: str) -> Optional[str]:
    """
    Attempts to extract the version string from a binary.
    """
    path = find_binary(binary_name)
    if not path:
        return None
    
    try:
        if binary_name == "ollama":
            # ollama version
            result = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=2)
            # Output is usually "ollama version is x.y.z"
            if result.returncode == 0:
                return result.stdout.strip().split(" ")[-1]
        
        elif binary_name == "llama-server":
            # llama-server doesn't have a simple --version, but we can check the help output
            result = subprocess.run([path, "--help"], capture_output=True, text=True, timeout=2)
            # Look for build version in the help text
            import re
            match = re.search(r"build\s+([a-zA-Z0-9_]+)", result.stdout)
            if match:
                return match.group(1)
    except Exception:
        pass
    return None

class DiscoveryManager:
    """
    Handles multi-tiered discovery of LLM models across the system.
    """
    def __init__(self, project_model_dir: str = "models"):
        self.project_model_dir = project_model_dir
        self.abs_project_model_dir = os.path.join(os.getcwd(), project_model_dir)
        
        # Global Hubs for macOS
        self.global_hubs = [
            os.path.expanduser("~/.ollama/models"),
            os.path.expanduser("~/.ollama/models/blobs"),
            os.path.expanduser("~/.cache/lm-studio/models"),
            os.path.expanduser("~/Library/Application Support/com.nomic.gpt4all/"),
            "/opt/homebrew/Caskroom/",
        ]

    def scan_resident_models(self) -> List[Dict[str, str]]:
        """
        Performs multi-tiered scanning to find all available .gguf models.
        """
        resident_models = []
        seen_paths = set()

        # Tier 1: Internal Project Folder
        if os.path.exists(self.abs_project_model_dir):
            for f in os.listdir(self.abs_project_model_dir):
                if f.endswith(".gguf"):
                    path = os.path.join(self.abs_project_model_dir, f)
                    if path not in seen_paths:
                        resident_models.append({"name": f, "path": path, "source": "internal"})
                        seen_paths.add(path)

        # Tier 2: Active Process Inspection (llama-server)
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if proc.info['name'] and ('llama-server' in proc.info['name'] or 'llama' in proc.info['name']):
                    cmdline = proc.info['cmdline']
                    if cmdline:
                        for i, arg in enumerate(cmdline):
                            if arg == "-m" or arg == "--model":
                                if i + 1 < len(cmdline):
                                    model_path = cmdline[i+1]
                                    if os.path.exists(model_path) and model_path.endswith(".gguf"):
                                        if model_path not in seen_paths:
                                            resident_models.append({
                                                "name": os.path.basename(model_path),
                                                "path": model_path,
                                                "source": "active_process"
                                            })
                                            seen_paths.add(model_path)
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        # Tier 2.5: Direct API Query (The "Obsidian" Handshake)
        # Check common ports for llama-server / ollama
        for port in [8080, 11434]:
            try:
                # llama-server provides /props; ollama provides /api/tags or similar
                # We focus on llama-server /props for the exact file path
                url = f"http://127.0.0.1:{port}/props"
                with urllib.request.urlopen(url, timeout=0.5) as response:
                    data = json.loads(response.read().decode())
                    # llama-server /props returns a JSON with 'model_path' or similar
                    model_path = data.get("model_path") or data.get("model")
                    if model_path and os.path.exists(model_path) and model_path.endswith(".gguf"):
                        if model_path not in seen_paths:
                            resident_models.append({
                                "name": os.path.basename(model_path),
                                "path": model_path,
                                "source": "api_query"
                            })
                            seen_paths.add(model_path)
            except Exception:
                continue

        # Tier 3: Global LLM Hubs
        for hub in self.global_hubs:
            if os.path.exists(hub):
                for root, dirs, files in os.walk(hub):
                    for f in files:
                        if f.endswith(".gguf"):
                            path = os.path.join(root, f)
                            if path not in seen_paths:
                                resident_models.append({
                                    "name": f,
                                    "path": path,
                                    "source": "global_hub"
                                })
                                seen_paths.add(path)

        return resident_models

    @staticmethod
    def engine_to_format(engine_id: str) -> Dict[str, Any]:
        """
        Maps an engine ID to its required model format and search tags.
        """
        mapping = {
            "llama_cpp": {
                "format": "GGUF",
                "tags": ["gguf", "quantized"],
                "extension": ".gguf"
            },
            "ollama": {
                "format": "Ollama Library",
                "tags": ["ollama"],
                "extension": "library"
            },
            "omlx": {
                "format": "oMLX Cloud",
                "tags": ["omlx"],
                "extension": "api"  # oMLX serves models dynamically, no local files needed
            },
            "mlx": {
                "format": "MLX",
                "tags": ["mlx"],
                "extension": ".mlx"
            },
            "transformers": {
                "format": "Safetensors",
                "tags": ["safetensors", "awq", "gptq"],
                "extension": ".safetensors"
            }
        }
        return mapping.get(engine_id, {"format": "Unknown", "tags": [], "extension": "unknown"})
