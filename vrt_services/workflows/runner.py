"""
Workflow Runner: Executes oMLX-powered multi-phase workflows on a target project.

Each workflow phase uses a designated oMLX model with specialized role:
  - chief_architect: strategic analysis, blueprinting, architecture review
  - velocity_drafter: rapid implementation, code generation
  - precision_auditor: quality review, security audit, correctness check
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, List, Optional

from vrt_services.inference import OmlxProvider


# Models from presets.json agency_config
MODEL_MAP = {
    "chief_architect": "Qwen3.6-35B-A3B-BF16-MLX",
    "precision_auditor": "Qwen3.6-35B-A3B-oQ6",
    "velocity_drafter": "Qwen3.6-35B-A3B-4bit-DWQ",
    "structured_engine": "Qwen3.6-35B-A3B-nvfp4",
    "reflex_agent": "Qwen3.5-0.8B-MLX-bf16",
}

# Files relevant to each workflow phase
PHASE_FILES = {
    "blueprint": [
        "docs/ARCHITECTURE.md",
        "core/api.py",
        "core/controller.py",
        "core/discovery.py",
        "core/leaderboard.py",
        "core/memory.py",
        "core/system_info.py",
        "core/preflight.py",
        "vrt_services/inference.py",
        "vrt_services/admin.py",
        "vrt_services/secretary.py",
        "vrt_services/writer.py",
        "vrt_services/safety.py",
        "models.py",
        "start.sh",
        "system_map.json",
        "SPEC.md",
    ],
    "parallel_coding": [
        # Files that will be modified - focus on core + services
        "core/api.py",
        "core/controller.py",
        "core/discovery.py",
        "core/leaderboard.py",
        "core/memory.py",
        "core/preflight.py",
        "vrt_services/inference.py",
        "vrt_services/admin.py",
        "vrt_services/secretary.py",
        "vrt_services/writer.py",
        "vrt_services/safety.py",
        "models.py",
    ],
    "audit": [
        # All project files for comprehensive review
        "core/api.py",
        "core/controller.py",
        "core/discovery.py",
        "core/leaderboard.py",
        "core/memory.py",
        "core/preflight.py",
        "vrt_services/inference.py",
        "vrt_services/admin.py",
        "vrt_services/secretary.py",
        "vrt_services/writer.py",
        "vrt_services/safety.py",
        "models.py",
        "start.sh",
        "docs/ARCHITECTURE.md",
        "SPEC.md",
    ],
}


def _read_file_safe(path: str, max_lines: int = 300) -> str:
    """Read a file safely, truncating if too large."""
    full_path = os.path.join(path, os.path.basename(path)) if not os.path.isabs(path) else path
    # Resolve relative to project root
    candidate = path if os.path.isabs(path) else os.path.join(path, path)

    # Try multiple resolution strategies
    candidates = [
        path,
        os.path.join(path, path),
        os.path.expanduser(path),
    ]

    for candidate_path in candidates:
        if os.path.isfile(candidate_path):
            try:
                with open(candidate_path, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                if len(lines) > max_lines:
                    return "".join(lines[:max_lines]) + f"\n\n# ... truncated ({len(lines) - max_lines} lines omitted)\n"
                return "".join(lines)
            except Exception:
                continue

    # Try relative to project root
    project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    candidate_path = os.path.join(project_root, path)
    if os.path.isfile(candidate_path):
        try:
            with open(candidate_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            if len(lines) > max_lines:
                return "".join(lines[:max_lines]) + f"\n\n# ... truncated ({len(lines) - max_lines} lines omitted)\n"
            return "".join(lines)
        except Exception:
            pass

    return f"# FILE NOT FOUND: {path}\n"


class WorkflowRunner:
    """Executes oMLX-powered multi-phase workflows on a target project."""

    def __init__(self, presets_path: str = None, project_root: str = None):
        self.presets_path = presets_path or os.path.join(
            os.path.expanduser("~"), "Engines", "presets.json"
        )
        self.project_root = project_root or os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )

        with open(self.presets_path, "r") as f:
            self.presets = json.load(f)

        self.agency_config = self.presets["agency_config"]
        self.workflows = self.presets["workflows"]
        self.handoffs = self.presets.get("handoffs", {})

    def list_workflows(self) -> List[str]:
        """List available workflow names."""
        return list(self.workflows.keys())

    def get_workflow_info(self, workflow_name: str) -> Dict[str, Any]:
        """Get detailed info about a workflow."""
        wf = self.workflows.get(workflow_name, {})
        return {
            "name": workflow_name,
            "phases": wf.get("phases", []),
            "handoff": self.handoffs.get(workflow_name, ""),
        }

    def _build_context(self, phase: str) -> str:
        """Build file context for a given phase."""
        file_list = PHASE_FILES.get(phase, [])
        # Filter to files that actually exist in the project
        existing_files = []
        for fp in file_list:
            # Try relative to project root
            candidate = os.path.join(self.project_root, fp)
            if os.path.isfile(candidate):
                existing_files.append((fp, candidate))

        if not existing_files:
            # Fallback: scan all .py files
            py_files = []
            for root, dirs, files in os.walk(self.project_root):
                # Skip __pycache__ and hidden dirs
                dirs[:] = [d for d in dirs if d != "__pycache__" and not d.startswith(".")]
                for f in files:
                    if f.endswith(".py") or f.endswith(".md") or f == "start.sh" or f == "system_map.json" or f == "SPEC.md":
                        full = os.path.join(root, f)
                        rel = os.path.relpath(full, self.project_root)
                        py_files.append((rel, full))
            existing_files = py_files[:30]  # Limit to avoid context overflow

        parts = [f"## Project: {self.agency_config['name']}\n"]
        parts.append(f"## Hardware: {self.agency_config['hardware_profile']}\n")
        parts.append(f"## Serving: {self.agency_config['serve_command']}\n\n")

        for rel_path, abs_path in existing_files:
            content = _read_file_safe(abs_path)
            parts.append(f"### File: {rel_path}\n```python\n{content}\n```\n")

        return "\n".join(parts)

    def run_phase(
        self,
        phase_name: str,
        model_role: str,
        context: str,
        user_prompt: str = None,
        system_prompt: str = None,
        max_tokens: int = 4096,
    ) -> str:
        """Execute a single workflow phase."""
        model_id = MODEL_MAP.get(model_role, MODEL_MAP["chief_architect"])

        provider = OmlxProvider(model=model_id)

        if not provider.check_health():
            return f"ERROR: oMLX provider unavailable at {provider.base_url}"

        if system_prompt is None:
            system_prompt = (
                f"You are the {model_role.replace('_', ' ').title()} of the {self.agency_config['name']} agency. "
                f"Hardware: {self.agency_config['hardware_profile']}. "
                f"Your role is to execute the '{phase_name}' phase of the workflow. "
                "Be thorough, precise, and actionable. Output structured results."
            )

        if user_prompt is None:
            user_prompt = (
                f"Execute the '{phase_name}' phase. Analyze the project code above and provide "
                f"your specialized {model_role} output. Be specific about file paths, line numbers, "
                "and concrete changes or recommendations."
            )

        print(f"\n{'='*60}")
        print(f"Phase: {phase_name}")
        print(f"Model: {model_id}")
        print(f"{'='*60}")

        result = provider.generate_response(
            prompt=user_prompt,
            system_prompt=system_prompt,
            max_tokens=max_tokens,
            temperature=0.3 if phase_name == "audit" else 0.7,
        )

        print(result)
        return result

    def run_workflow(
        self,
        workflow_name: str,
        project_context: str = None,
        phase_overrides: Dict[str, str] = None,
    ) -> Dict[str, str]:
        """Run a complete multi-phase workflow, chaining outputs between phases."""
        wf = self.workflows.get(workflow_name)
        if not wf:
            print(f"Unknown workflow: {workflow_name}")
            print(f"Available: {self.list_workflows()}")
            return {}

        phase_overrides = phase_overrides or {}
        results = {}
        accumulated_context = project_context or self._build_context("blueprint")

        for i, phase_def in enumerate(wf.get("phases", [])):
            phase_name = phase_def["phase"]
            model_role = phase_def["model"]

            # Build phase-specific prompt
            if phase_name in phase_overrides:
                user_prompt = phase_overrides[phase_name]
            else:
                user_prompt = self._default_phase_prompt(phase_name, model_role, results)

            # Inject accumulated context from previous phases
            if results:
                prev_summary = "\n".join(
                    f"## Previous Phase ({k}):\n{v[:2000]}" for k, v in results.items()
                )
                user_prompt = f"Previous phase outputs:\n{prev_summary}\n\n---\n\n{user_prompt}"

            output = self.run_phase(phase_name, model_role, accumulated_context, user_prompt=user_prompt)
            results[phase_name] = output

        # Print handoff summary
        handoff_note = self.handoffs.get(workflow_name, "")
        if handoff_note:
            print(f"\n{'='*60}")
            print(f"Handoff: {handoff_note}")
            print(f"{'='*60}")

        return results

    def _default_phase_prompt(self, phase_name: str, model_role: str, prior_results: dict) -> str:
        """Generate default prompt for a phase."""
        prompts = {
            "blueprint": (
                f"Act as the {model_role}. Perform a comprehensive architectural blueprint of this project.\n\n"
                "Produce:\n"
                "1. **Architecture Assessment**: Current state, strengths, weaknesses\n"
                "2. **Issue Catalogue**: Bugs, gaps, technical debt (with file:line references)\n"
                "3. **Priority Roadmap**: Critical, important, nice-to-have fixes\n"
                "4. **Implementation Plan**: Step-by-step changes needed, organized by dependency order\n"
                "5. **Model Recommendations**: Which oMLX models fit which parts of the system"
            ),
            "parallel_coding": (
                f"Act as the {model_role}. Implement the changes identified in previous phases.\n\n"
                "For each change:\n"
                "1. State the file path and what needs to change\n"
                "2. Provide the complete updated file content\n"
                "3. Explain why the change was made\n"
                "Focus on correctness, security, and keeping changes minimal but effective."
            ),
            "audit": (
                f"Act as the {model_role}. Perform a precision audit of the work done.\n\n"
                "Check for:\n"
                "1. **Correctness**: Do the changes solve the identified problems?\n"
                "2. **Security**: Any new vulnerabilities (injection, auth bypass, etc.)?\n"
                "3. **Consistency**: Do changes follow existing patterns?\n"
                "4. **Completeness**: Are there gaps or missed edge cases?\n"
                "5. **Performance**: Any regressions or inefficiencies?\n"
                "Rate each area SAFE/AT_RISK/CRITICAL with specific file:line references."
            ),
        }
        return prompts.get(phase_name, f"Execute the '{phase_name}' phase as the {model_role}.")


def main():
    """CLI entry point: python -m vrt_services.workflows.runner <workflow_name>"""
    import sys

    workflow_name = sys.argv[1] if len(sys.argv) > 1 else "app_stack"

    runner = WorkflowRunner()
    print(f"Available workflows: {runner.list_workflows()}")
    print(f"Running: {workflow_name}\n")

    results = runner.run_workflow(workflow_name)

    # Save results
    output_dir = os.path.join(runner.project_root, "workflow_output")
    os.makedirs(output_dir, exist_ok=True)
    for phase_name, output in results.items():
        out_path = os.path.join(output_dir, f"{phase_name}.md")
        with open(out_path, "w") as f:
            f.write(f"# {phase_name}\n\n{output}")
        print(f"\nSaved: {out_path}")


if __name__ == "__main__":
    main()
