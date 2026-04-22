import os
import sys
import subprocess
import yaml
import platform
from typing import List, Tuple

try:
    import psutil
except ImportError:
    psutil = None

class SovereignPreflight:
    """
    Sovereign Preflight Guardrail System.
    Ensures the environment is stable, dependencies are met, and hardware is sufficient
    before the VRT_ Ecosystem ignites.
    """
    
    REQUIRED_PACKAGES = ["psutil", "fastapi", "uvicorn", "yaml", "httpx"]
    REQUIRED_PORTS = [8000, 8080, 8081, 8082]
    REQUIRED_DIRS = ["vault/sessions", "logs"]
    
    # Approximate model sizes in GB for validation
    MODEL_SIZE_ESTIMATES = {
        "gemma-2b-it": 3.0,
        "gemma-9b-it": 8.0,
        "tinyllama": 1.5
    }

    def __init__(self, config_path: str = 'config.yaml'):
        self.config_path = config_path
        self.results = []

    def log(self, message: str, status: str = "INFO"):
        symbol = "✅" if status == "SUCCESS" else "❌" if status == "FAIL" else "ℹ️"
        self.results.append(f"{symbol} [{status}] {message}")
        print(f"{symbol} [{status}] {message}")

    def check_venv(self):
        """Audit if the system is running in a virtual environment."""
        in_venv = sys.prefix != sys.base_prefix
        if in_venv:
            self.log("Virtual Environment detected.", "SUCCESS")
        else:
            self.log("Running in global Python environment. Warning: Global package pollution may occur.", "WARN")

    def check_dependencies(self):
        """Enforce that all required packages are installed."""
        missing = []
        for pkg in self.REQUIRED_PACKAGES:
            try:
                __import__(pkg if pkg != "yaml" else "yaml")
            except ImportError:
                missing.append(pkg)
        
        if not missing:
            self.log("All core dependencies are present.", "SUCCESS")
            return True
        else:
            self.log(f"Missing dependencies: {', '.join(missing)}", "FAIL")
            return False

    def clear_sockets(self):
        """Garbage collect zombie processes on required ports."""
        cleared_count = 0
        for port in self.REQUIRED_PORTS:
            try:
                # Find PID using the port
                pid = subprocess.check_output(["lsof", "-ti", f":{port}"]).decode().strip()
                if pid:
                    # Kill the process
                    subprocess.run(["kill", "-9"] + pid.splitlines(), check=True)
                    cleared_count += 1
            except subprocess.CalledProcessError:
                continue
        
        if cleared_count > 0:
            self.log(f"Cleared {cleared_count} zombie processes from ports.", "SUCCESS")
        else:
            self.log("No socket conflicts detected.", "SUCCESS")

    def ensure_directories(self):
        """Verify and create necessary system directories."""
        created = []
        for directory in self.REQUIRED_DIRS:
            if not os.path.exists(directory):
                os.makedirs(directory, exist_ok=True)
                created.append(directory)
        
        if created:
            self.log(f"Created missing directories: {', '.join(created)}", "SUCCESS")
        else:
            self.log("Directory integrity verified.", "SUCCESS")

    def validate_hardware(self):
        """Check if Unified Memory is sufficient for the configured models."""
        if not os.path.exists(self.config_path):
            self.log("config.yaml not found. Skipping hardware validation.", "WARN")
            return False

        with open(self.config_path, 'r') as f:
            config = yaml.safe_load(f)
        
        agent_mapping = config.get("AGENT_MAPPING", {})
        total_required_vram = 0.0
        
        for agent, details in agent_mapping.items():
            model = details.get("model")
            total_required_vram += self.MODEL_SIZE_ESTIMATES.get(model, 4.0) # Default 4GB if unknown

        # Detect total RAM (Unified Memory)
        try:
            import psutil
            total_ram_gb = psutil.virtual_memory().total / (1024**3)
        except Exception:
            self.log("Could not detect system RAM for validation.", "FAIL")
            return False

        if total_ram_gb < total_required_vram:
            self.log(f"Resource Conflict: Required ~{total_required_vram:.2f}GB, but only {total_ram_gb:.2f}GB detected.", "FAIL")
            return False
        
        self.log(f"Hardware validation passed. {total_ram_gb:.2f}GB available for {total_required_vram:.2f}GB load.", "SUCCESS")
        return True

    def run_all(self) -> bool:
        """Execute the full preflight sequence."""
        print("\n--- 🛡️  VRT_ SOVEREIGN PREFLIGHT CHECK ---")
        
        self.check_venv()
        
        if not self.check_dependencies():
            return False
            
        self.clear_sockets()
        self.ensure_directories()
        
        if not self.validate_hardware():
            return False
            
        print("--- ✅ PREFLIGHT COMPLETE: SYSTEM READY FOR IGNITION ---\n")
        return True

if __name__ == "__main__":
    preflight = SovereignPreflight()
    if not preflight.run_all():
        sys.exit(1)
