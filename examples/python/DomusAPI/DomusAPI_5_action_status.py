"""
@example DomusAPI_5_action_status.py

User-facing example: display pass, warning, and failure statuses with
DomusAPI's shared Livy category. These statuses are printed for a person
or API client, unlike the internal Result types in DomusAPI_4_results.py.
"""

import DomusAPI
from Auctor.Stylus.Colors.colors import Colors
from errors import ColorPart, handle_action
from utils import get_log_category


def main() -> None:
    logger = get_log_category("DomusAPI.status")

    # Default: every status part uses that status class's Auctor color.
    handle_action(
        DomusAPI.Pass("Runtime initialized", post_message="ready"),
        logger,
    )
    handle_action(
        DomusAPI.Warn("Optional integration", "Claude Code", "is not configured"),
        logger,
    )
    handle_action(
        DomusAPI.Fail("Requested model", "not installed"),
        logger,
    )

    # Selectively color only combined parts.
    handle_action(
        DomusAPI.Pass("Runtime check", "Python", "passed"),
        logger,
        color=DomusAPI.ColorPart.SYMBOL | DomusAPI.ColorPart.PRE_MESSAGE,
    )

    # Disable ANSI coloring entirely.
    handle_action(
        DomusAPI.Warn("Plain output mode", "status", "enabled"),
        logger,
        color=DomusAPI.ColorPart.NONE,
    )

    # Give the symbol, pre-message, value, and post-message different colors.
    handle_action(
        DomusAPI.Pass("Package", "Auctor", "is ready"),
        logger,
        color=DomusAPI.ColorPart.ALL,
        part_colors={
            DomusAPI.ColorPart.SYMBOL: Colors.FAIL,
            DomusAPI.ColorPart.PRE_MESSAGE: Colors.OKGREEN,
            DomusAPI.ColorPart.VALUES: Colors.OKBLUE,
            DomusAPI.ColorPart.POST_MESSAGE: Colors.WARNING,
        },
    )


if __name__ == "__main__":
    main()