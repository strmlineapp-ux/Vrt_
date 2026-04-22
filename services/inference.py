from abc import ABC, abstractmethod
import requests
import json
from typing import Optional

class BaseInferenceProvider(ABC):
    """
    Abstract Base Class for all LLM Inference Providers.
    Ensures a consistent interface regardless of the backend (Ollama, Llama.cpp, MLX, etc.)
    """
    
    def __init__(self, base_url: str):
        self.base_url = base_url

    @abstractmethod
    def generate_response(self, prompt: str, system_prompt: str = "", max_tokens: int = 512, temperature: float = 0.7, top_p: float = 0.9, repeat_penalty: float = 1.2) -> str:
        """
        Generates a response from the LLM.
        """
        pass

    @abstractmethod
    def check_health(self) -> bool:
        """
        Verifies if the provider is online and responding.
        """
        pass

class LlamaCppProvider(BaseInferenceProvider):
    """
    Provider for llama-server (llama.cpp).
    """
    
    def __init__(self, base_url: str = "http://localhost:8080"):
        super().__init__(base_url)
        self.endpoint = f"{self.base_url}/completion"

    def generate_response(self, prompt: str, system_prompt: str = "", max_tokens: int = 512, temperature: float = 0.7, top_p: float = 0.9, repeat_penalty: float = 1.2) -> str:
        full_prompt = f"<|system|>\n{system_prompt}\n<|user|>\n{prompt}\n<|assistant|>\n"
        
        payload = {
            "prompt": full_prompt,
            "n_predict": max_tokens,
            "temperature": temperature,
            "top_p": top_p,
            "repeat_penalty": repeat_penalty,
            "stop": ["<|user|>", "<|system|>", "User:"]
        }
        
        try:
            response = requests.post(self.endpoint, json=payload, timeout=120)
            response.raise_for_status()
            result = response.json()
            return result.get("content", "Error: No content returned from llama-server.")
        except Exception as e:
            return f"Llama.cpp Error: {str(e)}"

    def check_health(self) -> bool:
        try:
            response = requests.get(f"{self.base_url}/health", timeout=2.0)
            return response.status_code == 200
        except:
            return False

class OllamaProvider(BaseInferenceProvider):
    """
    Provider for Ollama.
    """
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        super().__init__(base_url)
        self.endpoint = f"{self.base_url}/api/generate"

    def generate_response(self, prompt: str, system_prompt: str = "", max_tokens: int = 512, temperature: float = 0.7, top_p: float = 0.9, repeat_penalty: float = 1.2) -> str:
        # Ollama handles system prompts separately in the payload
        payload = {
            "model": "gemma2", # Default model, should be configurable
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "options": {
                "num_predict": max_tokens,
                "temperature": temperature,
                "top_p": top_p,
                "repeat_penalty": repeat_penalty
            }
        }
        
        try:
            response = requests.post(self.endpoint, json=payload, timeout=120)
            response.raise_for_status()
            result = response.json()
            return result.get("response", "Error: No response returned from Ollama.")
        except Exception as e:
            return f"Ollama Error: {str(e)}"

    def check_health(self) -> bool:
        try:
            # Ollama doesn't have a standard /health, but /api/tags usually works
            response = requests.get(f"{self.base_url}/api/tags", timeout=2.0)
            return response.status_code == 200
        except:
            return False

class InferenceManager:
    """
    The Orchestrator for Inference.
    Allows the system to switch providers dynamically.
    """
    
    def __init__(self, provider_type: str = "llama_cpp", config: dict = None):
        self.provider_type = provider_type
        self.provider = self._initialize_provider(provider_type, config)

    def _initialize_provider(self, provider_type: str, config: dict) -> BaseInferenceProvider:
        if provider_type == "ollama":
            url = config.get("ollama_url", "http://localhost:11434") if config else "http://localhost:11434"
            return OllamaProvider(base_url=url)
        else:
            url = config.get("llama_cpp_url", "http://localhost:8080") if config else "http://localhost:8080"
            return LlamaCppProvider(base_url=url)

    def generate(self, prompt: str, system_prompt: str = "", **kwargs) -> str:
        return self.provider.generate_response(prompt, system_prompt, **kwargs)

    def is_healthy(self) -> bool:
        return self.provider.check_health()

# Backward compatibility for existing agents
class InferenceBridge(InferenceManager):
    """
    The high-level bridge used by agents to interact with the LLM.
    Handles automatic context injection from the Memory Vault.
    """
    def generate_response(self, prompt: str, system_prompt: str = "", user_uid: str = None, **kwargs) -> str:
        # Context Window Injection: Automatically fetch and inject history if user_uid is provided
        if user_uid:
            from core.memory import VrtMemory
            memory = VrtMemory()
            context = memory.format_context(user_uid)
            prompt = f"Context:\n{context}\n\nUser Request: {prompt}"
            
        return self.generate(prompt, system_prompt, **kwargs)

if __name__ == "__main__":
    # Test Llama.cpp
    llama = LlamaCppProvider()
    print(f"Llama.cpp Health: {llama.check_health()}")
    
    # Test Ollama
    ollama = OllamaProvider()
    print(f"Ollama Health: {ollama.check_health()}")
