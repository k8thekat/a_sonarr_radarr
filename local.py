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

import asyncio
import contextlib
import logging
from configparser import ConfigParser
from pathlib import Path
from time import time

from neko_devkit import Launcher, build_parser, run_launcher

from a_sonarr_radarr import Advisory, QualityProfile, RadarrAPI, RootFolder, Series, SonarrAPI, SystemStatus, to_size

LOCAL_DATA_PATH: Path = Path(__file__).parent.joinpath(".local_data")
RESPONSE_PATH: Path = Path(__file__).parent.joinpath(".responses")
LOGGER: logging.Logger = logging.getLogger(__name__)
TIMESTAMP_FORMAT = "%d/%m | %H:%M(%Z)"

# `.local.ini` is git ignored; `[SONARR]` and `[RADARR]` sections with `url`, `api_key` and an
# optional `url_base`.
CONFIG_PATH: Path = Path(__file__).parent.joinpath(".local.ini")


def arr_ini_load(section: str = "SONARR") -> tuple[str, str, str]:
    """Reads the instance URL, API key and optional URL base out of `.local.ini`.

    Parameters
    ----------
    section : :class:`str`
        The INI section to read from, by default ``"SONARR"``.

    """
    parser = ConfigParser()
    parser.read(CONFIG_PATH)
    data = parser[section]
    return data["url"], data["api_key"], data.get("url_base", "")


async def local_test() -> None:
    url, api_key, url_base = arr_ini_load()
    async with SonarrAPI(base_url=url, api_key=api_key, url_base=url_base) as sonarr:
        status: SystemStatus = await sonarr.connect()
        print(status.app_name, status.version, status.branch)

        safe: bool
        advisories: list[Advisory]
        safe, advisories = sonarr.check_version()
        print("safe:", safe)
        for advisory in advisories:
            print(advisory.cve, advisory.severity, advisory.summary)

        library: list[Series] = await sonarr.library()
        print(len(library), "series")
        for series in library[:5]:
            print(series.id, series, to_size(series.size_on_disk))


async def radarr_test() -> None:
    url, api_key, url_base = arr_ini_load(section="RADARR")
    async with RadarrAPI(base_url=url, api_key=api_key, url_base=url_base) as radarr:
        status: SystemStatus = await radarr.connect()
        print(status.app_name, status.version, status.branch)

        library: list[Series] = await radarr.library()
        print(len(library), "movies")
        for movie in library[:5]:
            print(movie.id, movie, to_size(movie.size_on_disk))


async def build() -> None:
    url, api_key, url_base = arr_ini_load()
    async with SonarrAPI(base_url=url, api_key=api_key, url_base=url_base) as sonarr:
        await sonarr.connect()
        profiles: list[QualityProfile] = await sonarr.quality_profiles()
        folders: list[RootFolder] = await sonarr.root_folders()
        print([(profile.id, profile.name) for profile in profiles])
        print([(folder.id, folder.path) for folder in folders])

        candidates: list[Series] = await sonarr.lookup(term="Frieren")
        for series in candidates[:3]:
            print(series.tvdb_id, series, "already added" if series.in_library else "addable")


class ArrLauncher(Launcher):
    radarr: bool


if __name__ == "__main__":
    # Logging section.
    LOGGER.name = "Local Logging - "
    _parser = build_parser()
    _parser.add_argument("-radarr", help="Run our radarr_test() function", default=False, required=False, action="store_true")
    _parsed_args: ArrLauncher = _parser.parse_known_args(namespace=ArrLauncher())[0]
    run_launcher(_parsed_args, local=local_test, build=build)

    # `-radarr` runs after the launcher, so it logs to the handler `-info` or `-debug` set up.
    stime: float = time()
    if _parsed_args.radarr:
        LOGGER.info("Running radarr_test()...")
        with contextlib.suppress(KeyboardInterrupt, RuntimeError, asyncio.CancelledError):
            asyncio.run(radarr_test())
        LOGGER.info("Completed in %s seconds...", format(time() - stime, ".3f"))
