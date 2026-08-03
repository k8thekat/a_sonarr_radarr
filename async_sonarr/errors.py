"""Copyright (C) 2021-2026 Katelynn Cadwallader.

This file is part of Sonarr API Wrapper.

Sonarr API wrapper is free software; you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation; either version 3, or (at your option)
any later version.

Sonarr API wrapper is distributed in the hope that it will be useful, but WITHOUT
ANY WARRANTY; without even the implied warranty of MERCHANTABILITY
or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public
License for more details.

You should have received a copy of the GNU General Public License
along with Sonarr API wrapper; see the file COPYING.  If not, write to the Free
Software Foundation, 51 Franklin Street - Fifth Floor, Boston, MA
02110-1301, USA.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from ._types import ValidationFailure

__all__ = (
    "SonarrAuthError",
    "SonarrConnectionError",
    "SonarrError",
    "SonarrNotFoundError",
    "SonarrValidationError",
)

LOGGER = logging.getLogger("sonarr.errors")


class SonarrError(Exception):
    """Raised when Sonarr answers with a status code we did not ask for.

    Attributes
    ----------
    status_code: :class:`int`
        The HTTP status code Sonarr replied with.
    url: :class:`str`
        The URL that was requested, with the API key already stripped by the caller.
    error_reason: :class:`str`
        A human readable reason, taken from Sonarr's body when it supplied one.

    """

    def __init__(self, status_code: int, url: str, error_reason: str) -> None:
        self.status_code: int = status_code
        self.url: str = url
        self.error_reason: str = error_reason
        message = "We encountered an error during a request to Sonarr '%s'. Current URL: '%r' | Status Code: '%s'"
        super().__init__(message, error_reason, url, status_code)
        LOGGER.error(message, error_reason, url, status_code)


class SonarrAuthError(SonarrError):
    """Raised on a `401` or `403`; the API key is wrong, or the instance is behind something that ate the header."""


class SonarrNotFoundError(SonarrError):
    """Raised on a `404`; usually a series id that is no longer in the library."""


class SonarrValidationError(SonarrError):
    """Raised on a `400`, which is how Sonarr reports a refused body rather than a broken one.

    Sonarr answers a rejected write with an array of failures rather than a single message — adding a
    duplicate series is a `400`, not a conflict — so the individual messages are kept for a caller that
    wants to show them.

    Attributes
    ----------
    failures: :class:`list[ValidationFailure]`
        The raw failures as Sonarr sent them.

    """

    def __init__(self, status_code: int, url: str, failures: list[ValidationFailure]) -> None:
        self.failures: list[ValidationFailure] = failures
        super().__init__(status_code, url, self.summary)

    @property
    def summary(self) -> str:
        """Returns every failure message joined into one line, for a caller that only wants to say what went wrong."""
        messages: list[str] = []
        for failure in self.failures:
            reason: Optional[str] = failure.get("errorMessage")
            field: Optional[str] = failure.get("propertyName")
            if reason is None:
                continue
            messages.append(f"{field}: {reason}" if field else reason)
        return " · ".join(messages) if messages else "Sonarr refused the request without saying why."


class SonarrConnectionError(SonarrError):
    """Raised when the request never reached Sonarr at all — DNS, refused connection, or a timeout.

    Carries a status code of `0`, since there was never a response to read one from.
    """

    def __init__(self, url: str, error_reason: str) -> None:
        super().__init__(0, url, error_reason)
