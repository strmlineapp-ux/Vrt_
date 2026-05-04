from abc import ABC, abstractmethod
import json
import os
import requests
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
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "gemma4:latest"):
        super().__init__(base_url)
        self.endpoint = f"{self.base_url}/api/generate"
        self.model = model

    def generate_response(self, prompt: str, system_prompt: str = "", max_tokens: int = 512, temperature: float = 0.7, top_p: float = 0.9, repeat_penalty: float = 1.2) -> str:
        # Ollama handles system prompts separately in the payload
        payload = {
            "model": self.model, # Configurable model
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

class OmlxProvider(BaseInferenceProvider):
    """
    Provider for oMLX (on-device Machine Learning eXecution).
    Uses OpenAI-compatible /v1/chat/completions endpoint.
    oMLX dynamically loads/swap models on demand.
    """

    def __init__(self, base_url: str = "http://localhost:8080", api_key: str = None, model: str = None):
        super().__init__(base_url)
        self.api_key = api_key or os.getenv("OMLX_API_KEY", "omlx-5y09wbj7ey4k3jsp")
        self.model = model  # None = let oMLX use its default

    def generate_response(self, prompt: str, system_prompt: str = "", max_tokens: int = 512, temperature: float = 0.7, top_p: float = 0.9, repeat_penalty: float = 1.2) -> str:
        # oMLX doesn't support repeat_penalty; uses its own KV-cache optimization
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "messages": messages,
            "n_predict": max_tokens,  # oMLX uses n_predict, not max_tokens
            "temperature": temperature,
            "top_p": top_p,
        }
        if self.model:
            payload["model"] = self.model

        try:
            response = requests.post(
                f"{self.base_url}/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json=payload,
                timeout=300,
            )
            response.raise_for_status()
            result = response.json()
            return result.get("choices", [{}])[0].get("message", {}).get("content", "Error: No content returned from oMLX.")
        except Exception as e:
            return f"oMLX Error: {str(e)}"

    def check_health(self) -> bool:
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5.0)
            return response.status_code == 200
        except:
            return False

    def list_models(self) -> list:
        """List available oMLX models."""
        try:
            response = requests.get(
                f"{self.base_url}/v1/models",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=5.0,
            )
            response.raise_for_status()
            return [m["id"] for m in response.json().get("data", [])]
        except:
            return []

    def load_model(self, model_id: str) -> bool:
        """Trigger oMLX to load a specific model (oMLX does this on-demand, but we can hint)."""
        # oMLX loads models automatically on first chat completion with that model ID.
        # We trigger a lightweight completion to force load.
        try:
            response = requests.post(
                f"{self.base_url}/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={"model": model_id, "messages": [{"role": "user", "content": "."}], "max_tokens": 1},
                timeout=120,
            )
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
            model = config.get("ollama_model", "gemma4:latest") if config else "gemma4:latest"
            return OllamaProvider(base_url=url, model=model)
        elif provider_type == "omlx":
            url = config.get("omlx_url", "http://localhost:8080") if config else "http://localhost:8080"
            api_key = config.get("omlx_api_key", None)
            model = config.get("omlx_model", None)
            return OmlxProvider(base_url=url, api_key=api_key, model=model)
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
