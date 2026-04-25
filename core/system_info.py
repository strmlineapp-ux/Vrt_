import os
import platform
import subprocess
from pathlib import Path
try:
    import psutil
except ImportError:
    psutil = None
from dataclasses import dataclass
from typing import Dict, Any

@dataclass
class SystemSpecs:
    cpu_arch: str
    total_ram_gb: float
    available_ram_gb: float
    os_version: str
    machine: str
    is_apple_silicon: bool
    unified_memory_gb: float = 0.0

class VrtSystemInfo:
    """
    Hardware Diagnostic Module for the VRT_ Ecosystem.
    Detects system specifications to optimize model loading and VRAM budgeting.
    """
    
    def __init__(self):
        self.psutil = psutil
        self.specs = self._detect_hardware()

    def _detect_hardware(self) -> SystemSpecs:
        """
        Performs a comprehensive hardware scan.
        """
        # Basic OS/Arch info
        cpu_arch = platform.machine()
        os_version = platform.platform()
        machine = platform.node()
        
        # RAM info
        if self.psutil:
            ram = self.psutil.virtual_memory()
            total_ram = ram.total / (1024**3)
            available_ram = ram.available / (1024**3)
        else:
            total_ram = 0.0
            available_ram = 0.0
        
        # OS-Aware VRAM Detection
        is_apple_silicon = (cpu_arch == 'arm64' and platform.system() == 'Darwin')
        unified_memory = 0.0

        if platform.system() == 'Darwin':
            if is_apple_silicon:
                # Apple Silicon: Unified Memory
                unified_memory = total_ram
            else:
                # Intel Mac: Try to find discrete GPU VRAM (simplified)
                unified_memory = total_ram * 0.5
        elif platform.system() == 'Windows' or platform.system() == 'Linux':
            # NVIDIA VRAM Detection via nvidia-smi
            try:
                vram_output = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=memory.total", "--format=csv,nounits,noheader"],
                    encoding='utf-8'
                ).strip()
                if vram_output:
                    unified_memory = float(vram_output.split('\\n')[0]) / 1024 # Convert MB to GB
            except Exception:
                # Fallback: 70% of System RAM for CPU offloading
                unified_memory = total_ram * 0.7
        else:
            unified_memory = total_ram * 0.7
            
        return SystemSpecs(
            cpu_arch=cpu_arch,
            total_ram_gb=round(total_ram, 2),
            available_ram_gb=round(available_ram, 2),
            os_version=os_version,
            machine=machine,
            is_apple_silicon=is_apple_silicon,
            unified_memory_gb=round(unified_memory, 2)
        )

    def get_specs(self) -> Dict[str, Any]:
        """Returns the detected hardware specs as a dictionary."""
        return {
            "cpu_arch": self.specs.cpu_arch,
            "total_ram_gb": self.specs.total_ram_gb,
            "available_ram_gb": self.specs.available_ram_gb,
            "os_version": self.specs.os_version,
            "is_apple_silicon": self.specs.is_apple_silicon,
            "unified_memory_gb": self.specs.unified_memory_gb
        }

    def get_current_usage(self) -> Dict[str, float]:
        """Returns current memory usage in GB."""
        if self.psutil:
            ram = self.psutil.virtual_memory()
            return {
                "used_gb": round(ram.used / (1024**3), 2),
                "total_gb": round(ram.total / (1024**3), 2),
                "percent": ram.percent
            }
        return {"used_gb": 0.0, "total_gb": 0.0, "percent": 0.0}

    def get_system_tier(self) -> Dict[str, Any]:
        """
        Categorizes the system into a performance tier based on unified memory.
        Returns a tier name and a recommended model configuration.
        """
        mem = self.specs.unified_memory_gb
        
        if mem >= 64:
            tier = "M5 Max - Ultra"
            recommendation = {
                "Vrt_Secretary": "gemma-2b-it",
                "Vrt_Writer": "gemma-9b-it",
                "Vrt_Admin": "gemma-2b-it"
            }
        elif mem >= 32:
            tier = "M5 Pro - Balanced"
            recommendation = {
                "Vrt_Secretary": "gemma-2b-it",
                "Vrt_Writer": "gemma-2b-it", # Downgrade writer to save VRAM
                "Vrt_Admin": "gemma-2b-it"
            }
        else:
            tier = "Standard - Lightweight"
            recommendation = {
                "Vrt_Secretary": "tinyllama",
                "Vrt_Writer": "gemma-2b-it",
                "Vrt_Admin": "tinyllama"
            }
            
        return {
            "tier": tier,
            "unified_memory": mem,
            "recommendations": recommendation
        }

    def check_vram_budget(self, model_size_gb: float) -> bool:
        """
        Checks if the requested model size fits within 90% of available unified memory.
        Returns True if it fits, False otherwise.
        """
        # Enforce the 80% VRAM limit as per the new Sovereign Cloud Scout spec
        budget = self.specs.unified_memory_gb * 0.8
        return model_size_gb <= budget

if __name__ == "__main__":
    info = VrtSystemInfo()
    print("--- VRT_ Hardware Diagnostics ---")
    print(f"Architecture: {info.specs.cpu_arch}")
    print(f"Apple Silicon: {info.specs.is_apple_silicon}")
    print(f"Total RAM: {info.specs.total_ram_gb} GB")
    print(f"Unified Memory Budget: {info.specs.unified_memory_gb} GB")
    print(f"Available RAM: {info.specs.available_ram_gb} GB")
    print("---------------------------------")
