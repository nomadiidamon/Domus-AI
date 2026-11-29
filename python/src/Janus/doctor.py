""" 
Checks for all needed dependencies: Python, Ollama, Claude, Git, Models, MCP validation, and more. If any dependencies are missing, it will prompt the user to install them.
@todo: Add checks to ensure all entries to src/DomusData/models.json have a valid matching modelfile
"""
import subprocess
from utils import get_log_category
from errors import Fail, Pass, Warn, handle_action
import urllib.request
import urllib.error
from typing import Dict, List, Tuple
from pathlib import Path
from Hestia.software.doctor import Doctor
from Janus.requirements import build_registry as _build_checker

logger = get_log_category(__name__)

## @todo: Read the config for the correct OLLAMA_API_BASE URL instead of hardcoding it.
OLLAMA_API_BASE = "http://localhost:11434"

def check_dependencies() -> Tuple[bool, Dict[str, bool]]:
    """
    Check for all required dependencies.
    
    Returns:
        Tuple of (all_satisfied, dependency_status_dict)
    """
    print("\n[CHECK] Checking Dependencies")
    print("-" * 50)
    
    report = Doctor(_build_checker()).run()
    results = report.dependencies
    status = {name: result.is_satisfied for name, result in results.items()}

    for name, result in results.items():
        if result.is_satisfied:
            handle_action(Pass(f"{name}:", result.version or result.message), logger)
        elif not result.required:
            handle_action(Warn(f"{name}:", result.message, "(optional)"), logger)
        else:
            handle_action(Fail(f"{name}:", result.message), logger)

    if not report.healthy:
        handle_action(Fail("REQUIRED dependencies missing:"), logger)
        for name, result in results.items():
            if result.required and not result.is_satisfied:
                print(f"  - {name} -- {_install_instructions(name, result.kind.value, result.version_specifier)}")

    missing_optional = [
        name for name, result in results.items()
        if not result.is_satisfied and not result.required
    ]
    if missing_optional:
        handle_action(Warn("OPTIONAL dependencies missing:"), logger)
        for name in missing_optional:
            result = results[name]
            print(f"  - {name} -- {_install_instructions(name, result.kind.value, result.version_specifier)}")

    return report.healthy, status

def check_single_dependency(name: str) -> bool:
    """Check one registered dependency, including its declared version constraint."""
    registry = _build_checker()
    if name not in registry.dependencies:
        return False

    result = Doctor(registry).run(names=[name]).dependencies.get(name)
    return result is not None and result.is_satisfied

def _install_instructions(name: str, kind: str, version_specifier: str | None) -> str:
    if kind == "python_package":
        return f'python -m pip install --upgrade "{name}{version_specifier or ""}"'
    return f"Please install {name} and ensure it is on PATH"

def _check_ollama_server_running(timeout: int = 3) -> bool:
    """
    Check whether the Ollama server is reachable via its health endpoint.

    Uses a plain HTTP request with a short timeout -- no subprocess involved,
    so it cannot hang due to child process pipe issues.

    Args:
        timeout: Seconds to wait before giving up.

    Returns:
        True if the server responded, False otherwise.
    """
    try:
        urllib.request.urlopen(f"{OLLAMA_API_BASE}/api/tags", timeout=timeout)
        return True
    except urllib.error.URLError:
        return False
    except Exception:
        return False

def check_models() -> Tuple[bool, List[str]]:
    """
    Check if configured models are available in Ollama.
    
    Returns:
        Tuple of (models_found, list_of_model_names)
    """
    print("\n[MODELS] Checking Models")
    print("-" * 50)
    
    if not _check_ollama_server_running():
        handle_action(Warn("Ollama server is not running", post_message="-- cannot list models"), logger)
        print("  Start it with:  ollama serve")
        return False, []

    try:
        result = subprocess.run(
            ["ollama", "list"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode != 0:
            handle_action(Warn("Could not list Ollama models", values=result.stderr), logger)
            return False, []
        
        models = []
        if result.stdout:
            lines = result.stdout.strip().split('\n')[1:]  # Skip header
            for line in lines:
                if line.strip():
                    model_name = line.split()[0]
                    models.append(model_name)
                    handle_action(Pass("Found model:", model_name), logger)
        
        if not models:
            handle_action(Warn("No models installed"), logger)
            print("Run 'ollama pull <model>' to download a model")
            return False, []
        
        return True, models
        
    except FileNotFoundError:
        handle_action(Fail("Ollama not found", post_message="- cannot check models"), logger)
        return False, []
    except subprocess.TimeoutExpired:
        handle_action(Warn("Ollama check timed out"), logger)
        return False, []
    except Exception as e:
        handle_action(Fail("Error checking models:", e), logger)
        return False, []

def check_mcp() -> Tuple[bool, Dict]:
    """
    Check MCP server configuration.
    
    Returns:
        Tuple of (config_valid, config_info)
    """
    print("\n[MCP] Checking MCP Configuration")
    print("-" * 50)
    
    try:
        from Janus.paths import get_mcp_path
        
        mcp_path = get_mcp_path()
        config_file = mcp_path / "servers.json"
        
        if not config_file.exists():
            handle_action(Warn("MCP configuration not found", values=config_file), logger)
            return False, {}
        
        import json
        with open(config_file, 'r') as f:
            config = json.load(f)
        
        if not config:
            handle_action(Warn("No MCP servers configured"), logger)
            return False, config
        
        handle_action(Pass("Found MCP server(s) configured:", len(config)), logger)
        for server in config:
            print(f"  - {server}")
        
        return True, config
        
    except ImportError:
        handle_action(Fail("Could not import paths module"), logger)
        return False, {}
    except FileNotFoundError:
        handle_action(Warn("MCP configuration not found"), logger)
        return False, {}
    except json.JSONDecodeError as e:
        handle_action(Fail("Invalid MCP configuration:", e), logger)
        return False, {}
    except Exception as e:
        handle_action(Fail("Error checking MCP:", e), logger)
        return False, {}

def full_diagnostic() -> bool:
    """
    Run full diagnostic suite.
    
    Returns:
        True if all critical checks passed, False otherwise
    """
    logger.info("Starting full diagnostic")
    print("\n" + "=" * 50)
    print("[FIND] Local AI Runtime Diagnostic")
    print("=" * 50)
    
    deps_ok, dep_status = check_dependencies()
    print("\n**DEPENDENCIES CHECK COMPLETE**")
    print("\n" + "=" * 50)
    models_ok, models = check_models()
    print("\n**MODELS CHECK COMPLETE**")
    print("\n" + "=" * 50)
    mcp_ok, mcp_config = check_mcp()
    print("\n**MCP CHECK COMPLETE**")
    
    # Summary
    print("\n" + "=" * 50)
    print("[SUMMARY] Diagnostic Summary")
    print("=" * 50)
    handle_action(
        Pass("Dependencies", post_message="passed")
        if deps_ok else Fail("Dependencies", post_message="FAILED"), logger,
    )
    handle_action(
        Pass("Models", post_message="passed")
        if models_ok else Warn("Models", post_message="WARNING"), logger,
    )
    handle_action(
        Pass("MCP Config", post_message="passed")
        if mcp_ok else Warn("MCP Config", post_message="WARNING"), logger,
    )
    print("=" * 50)
    
    if deps_ok:
        handle_action(Pass("Your environment is ready to use!"), logger)
        return True
    else:
        handle_action(Fail("Please fix the issues above before using the runtime"), logger)
        return False