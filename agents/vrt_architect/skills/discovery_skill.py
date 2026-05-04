import psutil
import socket
import requests
import yaml
import os
from typing import Dict, List

class HeuristicDiscovery:
    def __init__(self):
        self.ports_to_scan = {
            8080: "llama-server",
            8081: "vrt-writer",
            8082: "vrt-admin",
            11434: "ollama",
            8000: "vllm/api"
        }
        self.results = {"engines": [], "system": {}}

    def check_port(self, port: int) -> bool:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.5)
            return s.connect_ex(('127.0.0.1', port)) == 0

    def verify_engine_health(self, port: int, name: str) -> str:
        try:
            endpoint = f"http://127.0.0.1:{port}/health" if name != "ollama" else f"http://127.0.0.1:{port}/api/tags"
            response = requests.get(endpoint, timeout=1)
            return "HEALTHY" if response.status_code == 200 else "UNRESPONSIVE"
        except:
            return "PORT_OPEN_NO_RESPONSE"

    def scan(self):
        print("🛡️ Architect: Initiating Heuristic Hardware Scan...")
        for port, name in self.ports_to_scan.items():
            if self.check_port(port):
                status = self.verify_engine_health(port, name)
                self.results["engines"].append({
                    "name": name,
                    "port": port,
                    "status": status,
                    "url": f"http://127.0.0.1:{port}"
                })
        self.results["system"]["memory_gb"] = round(psutil.virtual_memory().total / (1024**3), 2)
        return self.results

if __name__ == "__main__":
    scanner = HeuristicDiscovery()
    report = scanner.scan()
    print(yaml.dump(report, default_flow_style=False))
