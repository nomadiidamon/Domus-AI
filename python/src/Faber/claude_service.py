"""
Handles the Claude Code integration through Ollama.
"""

import subprocess
from utils import get_log_category
from errors import Success, handle_result
from typing import Optional

from Faber.session import create_session, get_session, stop_session


logger = get_log_category(__name__)


CLAUDE_SESSION_NAME = "claude"


def ollama_launch_claude(
    model: str,
    auto_yes: bool = False
) -> Optional[subprocess.Popen]:

    if not model or not isinstance(model, str):
        raise ValueError(
            f"Model must be a non-empty string, got: {model}"
        )


    existing = get_session(CLAUDE_SESSION_NAME)

    if existing:
        handle_result(Success("Claude Code already running", value=existing.process), logger)
        return existing.process


    command = [
        "ollama",
        "launch",
        "claude",
        "--model",
        model
    ]


    if auto_yes:
        command.append("--yes")


    try:

        handle_result(
            Success(f"Launching Claude Code through Ollama using {model}", value=model),
            logger,
        )


        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )


        create_session(
            name=CLAUDE_SESSION_NAME,
            process=process,
            session_type="integration",
            metadata={
                "provider": "ollama",
                "integration": "claude",
                "model": model
            }
        )


        return process


    except FileNotFoundError:

        raise RuntimeError(
            "Ollama is not installed or not in PATH."
        )


def stop_claude():

    return stop_session(CLAUDE_SESSION_NAME)