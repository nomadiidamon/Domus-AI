from unittest.mock import Mock

import pytest
from Auctor.Livy import Livy

from Auctor.Stylus.Colors.colors import Colors
from errors import (
    ColorPart,
    Error,
    Fail,
    Pass,
    Result,
    Success,
    Warn,
    handle_action,
    handle_result,
)

pytestmark = pytest.mark.utils


@pytest.fixture
def action_livy(tmp_path):
    livy = Livy("DomusActionTests")
    log_file = tmp_path / "actions.log"
    assert livy.initialize(log_file)
    yield livy.create_category("Action"), log_file
    livy.shutdown()


def test_error_and_success_have_consistent_default_symbols():
    failure = Error("Could not load configuration")
    success = Success("Configuration loaded", {"enabled": True})

    assert failure.symbol == "[X]"
    assert success.symbol == "[OK]"
    assert success.value == {"enabled": True}


def test_result_supports_generic_success_values():
    result: Result[int] = Success("Model loaded", 3)

    assert isinstance(result, Success)
    assert result.value == 3


def test_handle_result_normalizes_exception_and_logs_with_context():
    logger = Mock()

    result = handle_result(ValueError("bad configuration"), logger, context="Janus")

    assert result == Error("Janus: bad configuration")
    logger.error.assert_called_once_with("[X] Janus: bad configuration")


def test_handle_result_accepts_error_record_without_logger():
    failure = Error("Missing model", symbol="[!] ")

    result = handle_result(failure, context="Faber")

    assert result == Error("Faber: Missing model", symbol="[!] ")


def test_handle_result_logs_error_and_success_with_livy_categories(tmp_path):
    livy = Livy("DomusErrors")
    log_file = tmp_path / "outcomes.log"
    assert livy.initialize(log_file)
    logger = livy.create_category("Test")

    try:
        failure = handle_result(Error("Could not load"), logger)
        success = handle_result(Success("Loaded", value=True), logger)
        log_output = log_file.read_text()
    finally:
        livy.shutdown()

    assert failure == Error("Could not load")
    assert success == Success("Loaded", value=True)
    assert "[Test] [X] Could not load" in log_output
    assert "[Test] [OK] Loaded" in log_output


@pytest.mark.parametrize(
    ("action", "level", "expected_color"),
    [
        (Pass("Installed", ["alpha", "beta"], "successfully"), "info", Colors.OKGREEN),
        (Fail("Installing", "alpha", "failed"), "error", Colors.FAIL),
        (Warn("Optional package", "alpha", "was skipped"), "warning", Colors.WARNING),
    ],
)
def test_handle_action_prints_and_logs_status(
    action, level, expected_color, action_livy, monkeypatch,
):
    from io import StringIO

    logger, log_file = action_livy
    log_method = Mock(wraps=getattr(logger, level))
    monkeypatch.setattr(logger, level, log_method)
    output = StringIO()

    returned = handle_action(action, logger, stream=output)

    printed = output.getvalue().rstrip("\n")
    plain = " ".join(str(part) for part in (action.symbol, action.pre_message,
                                             ", ".join(action.values)
                                             if isinstance(action.values, list)
                                             else action.values,
                                             action.post_message) if part)
    assert printed == f"{expected_color}{plain}{Colors.ENDC}"
    assert returned is action
    assert f"[Action] {plain}" in log_file.read_text()
    log_method.assert_called_once_with(plain)


def test_handle_action_colors_selected_components_only():
    from io import StringIO

    output = StringIO()
    action = Pass("Checking", "package", "installed")

    handle_action(
        action,
        color=ColorPart.SYMBOL | ColorPart.PRE_MESSAGE,
        stream=output,
    )

    assert output.getvalue() == (
        f"{Colors.OKGREEN}[OK]{Colors.ENDC} "
        f"{Colors.OKGREEN}Checking{Colors.ENDC} package installed\n"
    )


def test_handle_action_can_disable_color():
    from io import StringIO

    output = StringIO()
    handle_action(Fail("Could not install", "package"), color=ColorPart.NONE, stream=output)

    assert output.getvalue() == "[X] Could not install package\n"


def test_handle_action_colors_each_component_independently():
    from io import StringIO

    output = StringIO()
    action = Pass("Installing", "package", "complete")
    part_colors = {
        ColorPart.SYMBOL: Colors.FAIL,
        ColorPart.PRE_MESSAGE: Colors.OKGREEN,
        ColorPart.VALUES: Colors.OKBLUE,
        ColorPart.POST_MESSAGE: Colors.WARNING,
    }

    handle_action(action, color=ColorPart.ALL, part_colors=part_colors, stream=output)

    assert output.getvalue() == (
        f"{Colors.FAIL}[OK]{Colors.ENDC} "
        f"{Colors.OKGREEN}Installing{Colors.ENDC} "
        f"{Colors.OKBLUE}package{Colors.ENDC} "
        f"{Colors.WARNING}complete{Colors.ENDC}\n"
    )