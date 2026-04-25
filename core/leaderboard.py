import json
import os
from typing import List, Dict, Any, Optional
from huggingface_hub import InferenceClient
from core.discovery import DiscoveryManager

class LeaderboardOracle:
    """
    The Agnostic Oracle: Uses HF InferenceClient for dynamic scouting
    and falls back to manifest.json for baseline recommendations.
    """
    def __init__(self):
        self.discovery = DiscoveryManager()

    def get_cloud_scout_recommendations(self, os_type: str, vram_gb: float) -> List[Dict[str, Any]]:
        """
        The Cloud Scout: Uses HF InferenceClient to get dynamic recommendations
        based on hardware specs.
        """
        print(f"[Oracle] Scouting for {vram_gb}GB hardware on {os_type}...")
        token = os.getenv("HF_TOKEN")
        if not token:
            print("[Oracle] No HF_TOKEN found. Skipping Cloud Scout.")
            return []

        try:
            # Set a timeout for the client call
            client = InferenceClient(model="meta-llama/Llama-3.1-70B-Instruct", token=token)
            prompt = (
                f"Context: {os_type} system with {vram_gb}GB available memory. "
                "Recommend 4 SOTA LLMs (2 GGUF for local, 2 API for cloud) that maximize "
                "performance for these specific specs. "
                "CRITICAL: For local models, provide the exact Hugging Face Repo ID (e.g., 'bartowski/Llama-3-8B-Instruct-GGUF'). "
                "Return ONLY a JSON array of 4 objects. No conversational text, no markdown blocks. "
                "Fields: 'name', 'repo_id', 'type' (local/cloud), 'reason', 'estimated_size_gb' (for local)."
            )
            
            # Switch to chat_completion to bypass provider restrictions (e.g., Scaleway)
            messages = [{"role": "user", "content": prompt}]
            try:
                chat_response = client.chat_completion(messages=messages, max_tokens=500)
                response = chat_response.choices[0].message.content
            except Exception as chat_err:
                print(f"[Oracle] ChatCompletion failed: {str(chat_err)}")
                raise chat_err

            # Robust JSON extraction from response
            import re
            # Find the first '[' and last ']' to extract the array, ignoring surrounding text
            start_idx = response.find('[')
            end_idx = response.rfind(']')
            
            if start_idx != -1 and end_idx != -1:
                try:
                    json_str = response[start_idx:end_idx+1]
                    recs = json.loads(json_str)
                except json.JSONDecodeError:
                    # Fallback to regex if simple slicing fails
                    match = re.search(r"\[\s*\{.*\}\s*\]", response, re.DOTALL)
                    if match:
                        recs = json.loads(match.group())
                    else:
                        print("[Oracle] Failed to parse JSON from Scout response.")
                        return []
            else:
                print("[Oracle] No JSON array found in Scout response.")
                return []

            # Map to our internal schema
            formatted = []
            for r in recs:
                is_paid = r.get("type") == "cloud"
                formatted.append({
                    "name": r.get("name") or r.get("repo_id", "Unknown Model"),
                    "type": "sota",
                    "is_sota": True,
                    "is_paid": is_paid,
                    "price_per_1m": "Paid (API)" if is_paid else "Free (Local)",
                    "intelligence_score": 90.0, # Estimated
                    "speed_score": 80.0, # Estimated
                    "size_gb": r.get("estimated_size_gb", 0.0),
                    "format": "API" if is_paid else "GGUF",
                    "engine": "Cloud" if is_paid else "llama_cpp",
                    "repo_id": r.get("repo_id") or r.get("name"),
                    "filename": "api_endpoint" if is_paid else "model.gguf"
                })
            return formatted
        except Exception as e:
            print(f"[Cloud Scout Error] Critical failure during scouting: {str(e)}")
        
        return []


    def get_baseline_recommendations(self, engine_id: str, vram_gb: float, target_format: str) -> List[Dict[str, Any]]:
        """The final safety net: returns top recommendations from core/manifest.json."""
        try:
            with open("core/manifest.json", "r") as f:
                manifest = json.load(f)
            
            tiers = manifest.get("hardware_tiers", {})
            # Determine tier based on VRAM
            tier_key = "low"
            if vram_gb >= 64: tier_key = "high"
            elif vram_gb >= 16: tier_key = "medium"
            
            tier_data = tiers.get(tier_key, {})
            recs = [
                tier_data.get("recommended_speed"),
                tier_data.get("recommended_intelligence")
            ]
            
            results = []
            for rec in recs:
                if not rec: continue
                results.append({
                    "name": rec["model"],
                    "type": "sota",
                    "is_paid": False,
                    "price_per_1m": "Free (Local)",
                    "intelligence_score": 0.0, # Manifest doesn't have scores
                    "speed_score": 0.0,
                    "size_gb": rec["size_gb"],
                    "format": target_format,
                    "engine": engine_id,
                    "repo_id": rec["model"],
                    "filename": self._resolve_filename(rec["model"], DiscoveryManager.engine_to_format(engine_id))
                })
            return results
        except Exception as e:
            print(f"[Oracle] Manifest fallback failed: {e}")
            return []


    def _estimate_model_size(self, model_data: Dict) -> float:
        """
        Heuristic to estimate model size in GB based on name/tags.
        """
        name = model_data["model"].lower()
        if "70b" in name: return 40.0 # Quantized 70B
        if "30b" in name: return 20.0
        if "13b" in name: return 10.0
        if "8b" in name or "7b" in name: return 5.0
        return 2.0 # Default small model

    def _resolve_hf_repo(self, model_name: str, engine_id: str) -> str:
        """
        Maps a model name to a verified Hugging Face repository ID.
        Crucial for the download_model endpoint to function.
        """
        # Hard-mapped SOTA winners for GGUF/Llama.cpp
        SOTA_MAP = {
            "Llama-3-70B": "MaziyarPanahi/Llama-3-70B-Instruct-GGUF",
            "Llama-3-8B": "MaziyarPanahi/Llama-3-8B-Instruct-GGUF",
            "Mistral-Nemo-12B": "MaziyarPanahi/Mistral-Nemo-12B-Instruct-GGUF",
            "Gemma-2-27B": "bartowski/gemma-2-27b-it-GGUF",
            "Phi-3-Medium": "bartowski/Phi-3-medium-4k-instruct-GGUF",
        }
        
        # Try exact match first
        if model_name in SOTA_MAP:
            return SOTA_MAP[model_name]
        
        # Try fuzzy match (e.g., "Llama-3-70B-Instruct" contains "Llama-3-70B")
        for key, repo in SOTA_MAP.items():
            if key.lower() in model_name.lower():
                return repo
        
        # Fallback: assume the model name is the repo ID or try a common pattern
        return model_name

    def _resolve_filename(self, repo_id: str, engine_meta: Dict) -> str:
        """
        Resolves the likely filename for the model based on engine format.
        """
        ext = engine_meta["extension"]
        if ext == "library": return "latest" # Ollama handles this internally
        return f"model{ext}" # Placeholder for actual GGUF/Safetensor filename resolution
