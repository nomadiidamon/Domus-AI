"""Shared error and success outcomes for Domus-AI subsystems."""

from dataclasses import dataclass
from enum import Flag, auto
import sys
from typing import Any, ClassVar, Generic, Mapping, Optional, TextIO, TypeVar, Union

from Auctor.Livy import Category
from Auctor.Stylus.Colors.colors import Colors, Style

__all__ = [
    "Error",
    "Success",
    "Result",
    "handle_result",
    "ActionStatus",
    "Pass",
    "Fail",
    "Warn",
    "ColorPart",
    "handle_action",
]

T = TypeVar("T")


@dataclass(frozen=True)
class Error:
    """Internal failure outcome for decision-making and structured logging.

    Use ``Fail`` with ``handle_action`` when the failure should be printed
    or otherwise displayed to a user or API client.
    """

    message: str
    symbol: str = "[X]"


@dataclass(frozen=True)
class Success(Generic[T]):
    """Internal success outcome carrying a value for decision-making/logging.

    Use ``Pass`` with ``handle_action`` when the success should be printed
    or otherwise displayed to a user or API client.
    """

    message: str
    value: T
    symbol: str = "[OK]"


Result = Union[Success[T], Error]
"""Internal success-or-failure outcome; it is not a user-facing message."""


class ColorPart(Flag):
    """Message components to color when reporting an action status."""

    NONE = 0
    SYMBOL = auto()
    PRE_MESSAGE = auto()
    VALUES = auto()
    POST_MESSAGE = auto()
    ALL = SYMBOL | PRE_MESSAGE | VALUES | POST_MESSAGE


@dataclass(frozen=True)
class ActionStatus:
    """Base data for a user/client-facing status that should be displayed.

    Use ``Pass``, ``Fail``, or ``Warn`` with ``handle_action`` rather than
    ``Success``/``Error`` and ``handle_result`` for displayed information.
    """

    pre_message: str = ""
    values: Any = None
    post_message: str = ""

    symbol: ClassVar[str] = ""
    color: ClassVar[str] = ""
    log_level: ClassVar[str] = "info"


class Pass(ActionStatus):
    """User/client-facing successful action message; display with handle_action."""

    symbol = "[OK]"
    color = Colors.OKGREEN
    log_level = "info"


class Fail(ActionStatus):
    """User/client-facing failed action message; display with handle_action."""

    symbol = "[X]"
    color = Colors.FAIL
    log_level = "error"


class Warn(ActionStatus):
    """User/client-facing warning message; display with handle_action."""

    symbol = "[!]"
    color = Colors.WARNING
    log_level = "warning"


def _format_action_values(values: Any) -> str:
    if values is None:
        return ""
    if isinstance(values, (list, tuple, set, frozenset)):
        return ", ".join(str(value) for value in values)
    return str(values)


def _action_parts(action: ActionStatus) -> list[tuple[ColorPart, str]]:
    return [
        (ColorPart.SYMBOL, action.symbol),
        (ColorPart.PRE_MESSAGE, action.pre_message),
        (ColorPart.VALUES, _format_action_values(action.values)),
        (ColorPart.POST_MESSAGE, action.post_message),
    ]


def handle_action(
    action: ActionStatus,
    logger: Optional[Category] = None,
    *,
    color: ColorPart = ColorPart.ALL,
    part_colors: Optional[Mapping[ColorPart, str]] = None,
    stream: Optional[TextIO] = None,
) -> ActionStatus:
    """Print/display a user-facing status and optionally log it through Livy.

    ``color`` can combine individual message components with ``|`` (for
    example, ``ColorPart.SYMBOL | ColorPart.PRE_MESSAGE``), or use
    ``ColorPart.ALL`` / ``ColorPart.NONE``. Values that are a list, tuple,
    set, or frozenset are rendered as comma-separated items. ``part_colors``
    overrides the status color for selected components, allowing one line
    to use a different color for each part.
    """
    parts = [(part, text) for part, text in _action_parts(action) if text]
    plain_message = " ".join(text for _, text in parts)
    if color == ColorPart.ALL and not part_colors:
        output = Style(plain_message, action.color)
    else:
        output = " ".join(
            Style(text, (part_colors or {}).get(part, action.color))
            if color & part else text
            for part, text in parts
        )

    print(output, file=stream or sys.stdout)
    if logger is not None:
        getattr(logger, action.log_level)(plain_message)
    return action


def handle_result(
    error: Union[Result[T], Exception],
    logger: Optional[Category] = None,
    *,
    context: str = "",
) -> Result[T]:
    """Normalize an internal outcome and optionally log it through Livy.

    Exceptions are converted to ``Error`` records. Errors are logged at
    error level and successes at info level. This helper never prints or
    displays user/client-facing text and does not decide how the caller
    should recover; use ``handle_action`` for that.
    """
    if isinstance(error, Error):
        message = error.message
        result: Result[T] = Error(message=message, symbol=error.symbol)
    elif isinstance(error, Success):
        message = error.message
        result = Success(message=message, value=error.value, symbol=error.symbol)
    else:
        message = str(error) or type(error).__name__
        result = Error(message=message)

    if context:
        message = f"{context}: {message}"
        if isinstance(result, Success):
            result = Success(message=message, value=result.value, symbol=result.symbol)
        else:
            result = Error(message=message, symbol=result.symbol)

    if logger is not None:
        if isinstance(result, Success):
            logger.info(f"{result.symbol} {result.message}")
        else:
            logger.error(f"{result.symbol} {result.message}")
    return result