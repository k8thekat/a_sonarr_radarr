"""Copyright (C) 2021-2026 Katelynn Cadwallader.

This file is part of a_sonarr_radarr.

a_sonarr_radarr is free software; you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation; either version 3, or (at your option)
any later version.

a_sonarr_radarr is distributed in the hope that it will be useful, but WITHOUT
ANY WARRANTY; without even the implied warranty of MERCHANTABILITY
or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public
License for more details.

You should have received a copy of the GNU General Public License
along with a_sonarr_radarr; see the file COPYING.  If not, write to the Free
Software Foundation, 51 Franklin Street - Fifth Floor, Boston, MA
02110-1301, USA.
"""

from __future__ import annotations

import logging
import re
from typing import NamedTuple, Optional

__all__ = (
    "ADVISORIES",
    "MINIMUM_SAFE",
    "UNCHECKED",
    "Advisory",
    "Version",
    "affecting",
    "verdict",
)

LOGGER = logging.getLogger(__name__)

# Sonarr versions are four part, `4.0.17.2952`, and the build is the meaningful digit - the three
# advisory fixes below all landed as build bumps inside the same 4.0 line.
_VERSION_PATTERN: re.Pattern[str] = re.compile(r"^\D*(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:\.(\d+))?")


class Version(NamedTuple):
    """A parsed Sonarr version.

    A :class:`NamedTuple` so ordering comes from tuple comparison, which is exactly the
    major-then-minor-then-patch-then-build precedence Sonarr numbers imply.
    """

    major: int
    minor: int = 0
    patch: int = 0
    build: int = 0

    @classmethod
    def parse(cls, value: Optional[str]) -> Optional[Version]:
        """Parse a version string as Sonarr reports it in `GET /system/status`.

        Parameters
        ----------
        value : :class:`Optional[str]`
            The version, eg `4.0.17.2952`. Missing parts count as zero.

        Returns
        -------
        :class:`Optional[Version]`
            The parsed version, or `None` when it did not look like one at all.

        """
        if not value:
            return None
        match: Optional[re.Match[str]] = _VERSION_PATTERN.match(value.strip())
        if match is None:
            LOGGER.debug("<%s.%s> | Unparseable version | Value: %s", "Version", "parse", value)
            return None
        return cls(*(int(part) if part else 0 for part in match.groups()))

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}.{self.build}"


class Advisory(NamedTuple):
    """One published Sonarr security advisory, with the build that fixed it.

    .. warning::
        **CVE-2026-30976 - unauthenticated arbitrary file read (CWE-22), CVSS 8.6.**
        Files served by the API were not confined to the directory they were meant to come from, so an
        unauthenticated remote attacker could read anything the Sonarr process can - **including
        `config.xml`, which holds the API key this wrapper authenticates with, and the database
        credentials.** Windows only; macOS, Linux and the whole v3 line are unaffected. Present from
        v4.0 through 4.0.17.2949, fixed in **4.0.17.2952** (stable) / 4.0.17.2950 (develop).
        See https://github.com/advisories/GHSA-h393-v5hm-6h8f

    .. warning::
        **CVE-2026-30975 - authentication bypass by spoofing (CWE-290), CVSS 8.1 (NVD scores it 9.8).**
        An instance set to *Disabled for Local Addresses* without a reverse proxy that sanitises
        headers trusts a forged `X-Forwarded-For`, so a remote attacker can present as local and skip
        authentication entirely. Fixed in **4.0.16.2944** (stable) / 4.0.16.2942 (develop).
        See https://github.com/advisories/GHSA-h5qx-5hjf-7c9r

    .. note::
        Neither is reachable if Sonarr is not exposed to the internet, which remains the vendor's own
        advice - reach it over a VPN or Tailscale rather than a port forward. Patching is still the fix;
        this check exists so an unpatched instance is noticed rather than assumed.

    Attributes
    ----------
    cve : :class:`str`
        The CVE identifier.
    ghsa : :class:`str`
        The GitHub advisory identifier, which gives the short canonical link.
    summary : :class:`str`
        One line on what the flaw allows.
    fixed_in : :class:`Version`
        The first stable build that is not affected.
    introduced_in : :class:`Version`
        The first affected build; `4.0.0.0` for the v4-only issues.
    severity : :class:`str`
        The CVSS score and its band.
    windows_only : :class:`bool`
        Whether the flaw only reaches a Sonarr running on Windows.

    """

    cve: str
    ghsa: str
    summary: str
    fixed_in: Version
    introduced_in: Version
    severity: str
    windows_only: bool = False

    @property
    def url(self) -> str:
        """Returns the short canonical advisory link.

        `github.com/advisories/<GHSA>` rather than the path under the Sonarr repository - it resolves
        to the same page and is short enough to sit inside a log line or a Discord subtext.
        """
        return f"https://github.com/advisories/{self.ghsa}"

    @property
    def sentence(self) -> str:
        """Returns :attr:`summary` as a sentence.

        Only the first character is touched. `str.capitalize` lowercases everything after it, which
        turns `X-Forwarded-For` into `X-forwarded-for` and the `API key` into an `api key`.
        """
        return f"{self.summary[:1].upper()}{self.summary[1:]}."

    @property
    def label(self) -> str:
        """Returns the one line form used in a log record."""
        platform: str = " (Windows only)" if self.windows_only else ""
        return f"{self.cve} [{self.severity}]{platform} - {self.summary}; fixed in {self.fixed_in} - {self.url}"

    def affects(self, version: Version) -> bool:
        """Whether a given version falls inside this advisory's affected range."""
        return self.introduced_in <= version < self.fixed_in


# Ordered newest first, which is also most severe first for this set.
ADVISORIES: tuple[Advisory, ...] = (
    Advisory(
        cve="CVE-2026-30976",
        ghsa="GHSA-h393-v5hm-6h8f",
        summary="unauthenticated path traversal exposes config.xml and the API key",
        fixed_in=Version(4, 0, 17, 2952),
        introduced_in=Version(4, 0, 0, 0),
        severity="8.6 High",
        windows_only=True,
    ),
    Advisory(
        cve="CVE-2026-30975",
        ghsa="GHSA-h5qx-5hjf-7c9r",
        summary="X-Forwarded-For spoofing bypasses 'Disabled for Local Addresses' auth",
        fixed_in=Version(4, 0, 16, 2944),
        introduced_in=Version(0, 0, 0, 0),
        severity="8.1 High",
    ),
)

# The oldest build clear of everything in `ADVISORIES`.
MINIMUM_SAFE: Version = max(advisory.fixed_in for advisory in ADVISORIES)

# Real advisories that a version number cannot settle, so they are reported rather than tested.
# `CVE-2025-13131` has no fixed build at all - the vendor deferred it to v5 - and `CVE-2024-45247`
# was never given a public fixed version to compare against.
UNCHECKED: tuple[str, ...] = (
    (
        "CVE-2025-13131 - permissions on the Windows service binary allow local privilege escalation; "
        "the vendor rates it low and deferred the fix to v5, so no build number clears it."
    ),
    "CVE-2024-45247 - open redirect, 6.1 Medium; patched, but with no published fixed build to test.",
)


def affecting(version: Optional[Version], *, on_windows: Optional[bool] = None) -> list[Advisory]:
    """Return the advisories that apply to a version.

    .. warning::
        A clean result means only that this version is past every fix in :data:`ADVISORIES`. It is not
        an audit - see :data:`UNCHECKED` for the known issues no build number can settle, and
        :class:`Advisory` for what each flaw actually allows.

    Parameters
    ----------
    version : :class:`Optional[Version]`
        The running version. `None` - an unparseable answer - returns everything, because an unknown
        version is not a safe one.
    on_windows : :class:`Optional[bool]`, optional
        Whether the instance runs on Windows, by default `None` for unknown. A Windows-only advisory is
        kept when this is `None`, so an unknown platform never quietly drops a finding.

    Returns
    -------
    :class:`list[Advisory]`
        The advisories this version is exposed to, most severe first.

    """
    if version is None:
        return list(ADVISORIES)
    return [advisory for advisory in ADVISORIES if advisory.affects(version) and not (advisory.windows_only and on_windows is False)]


def verdict(version: Optional[Version], *, on_windows: Optional[bool] = None) -> tuple[bool, list[Advisory]]:
    """Check a version and log the outcome either way.

    Logged at `WARNING` when something applies and at `INFO` when nothing does, so a patched instance
    still leaves a record of having been checked rather than only ever being conspicuous by silence.

    Parameters
    ----------
    version : :class:`Optional[Version]`
        The running version.
    on_windows : :class:`Optional[bool]`, optional
        Whether the instance runs on Windows, by default `None`.

    Returns
    -------
    :class:`tuple[bool, list[Advisory]]`
        Whether the version passed, and the advisories that applied if it did not.

    """
    found: list[Advisory] = affecting(version=version, on_windows=on_windows)
    label: str = str(version) if version is not None else "unknown"

    if not found:
        LOGGER.info(
            "<%s> | Version check passed | Version: %s | Minimum: %s | Unchecked advisories: %s",
            "advisories.verdict",
            label,
            MINIMUM_SAFE,
            len(UNCHECKED),
        )
        return True, found

    LOGGER.warning(
        "<%s> | Version check FAILED | Version: %s | Minimum: %s | Affected by: %s",
        "advisories.verdict",
        label,
        MINIMUM_SAFE,
        len(found),
    )
    # One record per advisory, so a log reader gets the CVE and the link without the summary line
    # having to carry all of them; the full write-up lives on `Advisory`.
    for advisory in found:
        LOGGER.warning("<%s> | %s", "advisories.verdict", advisory.label)
    return False, found
