"""
@example DomusAPI_4_results.py

Internal-use example: represent a DomusAPI call outcome as Result so the
calling code can branch on Success or Error. This does not print a user
status; use DomusAPI_5_action_status.py for client-facing messages.
"""

import DomusAPI
from utils import get_log_category
from typing import Optional


def ask_with_result(model: str, prompt: str) -> DomusAPI.Result[str]:
    try:
        reply = DomusAPI.ask(model, prompt)
    except Exception as error:
        return DomusAPI.Error(str(error))
    return DomusAPI.Success("Response received", value=reply)


def main() -> Optional[str]:
    initialized = False
    model_started = False
    logger = get_log_category("DomusAPI.results")
    try:
        DomusAPI.init(suggested_host=".")
        initialized = True
        DomusAPI.start_model("mercury")
        model_started = True

        result: DomusAPI.Result[str] = ask_with_result(
            "mercury", "Summarize what a DomusAPI result represents."
        )
        result = DomusAPI.handle_result(result, logger, context="internal ask")

        if isinstance(result, DomusAPI.Error):
            return None

        return result.value
    finally:
        if model_started:
            DomusAPI.stop_model("mercury")
        if initialized:
            DomusAPI.shutdown()


if __name__ == "__main__":
    main()