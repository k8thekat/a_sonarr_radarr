# type: ignore
# ruff: noqa
import argparse
import asyncio
import contextlib
import datetime
import json
import logging
import subprocess
import sys
from argparse import Namespace
from configparser import ConfigParser
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path
from pprint import pformat, pprint
from time import time
from typing import Any, ClassVar, Optional

import aiohttp

from a_sonarr_radarr import (
    Advisory,
    CommandName,
    MonitorType,
    QualityProfile,
    RadarrAPI,
    RootFolder,
    Series,
    SonarrAPI,
    SystemStatus,
    to_size,
)

local_data_path: Path = Path(__file__).parent.joinpath("")
response_path: Path = Path(__file__).parent.joinpath("_responses")
LOGGER: logging.Logger = logging.getLogger(__name__)

# `local.ini` is git ignored; `[SONARR]` and `[RADARR]` sections with `url`, `api_key` and an
# optional `url_base`.
CONFIG_PATH: Path = Path(__file__).parent.joinpath("local.ini")


def ini_load(section: str = "SONARR") -> tuple[str, str, str]:
    """Reads the instance URL, API key and optional URL base out of `local.ini`.

    Parameters
    ----------
    section: :class:`str`
        The INI section to read from, by default ``"SONARR"``.

    """
    parser = ConfigParser()
    parser.read(CONFIG_PATH)
    data = parser[section]
    return data["url"], data["api_key"], data.get("url_base", "")


async def local_test() -> None:
    url, api_key, url_base = ini_load()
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
    url, api_key, url_base = ini_load(section="RADARR")
    async with RadarrAPI(base_url=url, api_key=api_key, url_base=url_base) as radarr:
        status: SystemStatus = await radarr.connect()
        print(status.app_name, status.version, status.branch)

        library: list[Series] = await radarr.library()
        print(len(library), "movies")
        for movie in library[:5]:
            print(movie.id, movie, to_size(movie.size_on_disk))


async def build() -> None:
    url, api_key, url_base = ini_load()
    async with SonarrAPI(base_url=url, api_key=api_key, url_base=url_base) as sonarr:
        await sonarr.connect()
        profiles: list[QualityProfile] = await sonarr.quality_profiles()
        folders: list[RootFolder] = await sonarr.root_folders()
        print([(profile.id, profile.name) for profile in profiles])
        print([(folder.id, folder.path) for folder in folders])

        candidates: list[Series] = await sonarr.lookup(term="Frieren")
        for series in candidates[:3]:
            print(series.tvdb_id, series, "already added" if series.in_library else "addable")


def write_data_to_file(file_name: str, data: Any, path: Path = response_path, mode: str = "w", **kwargs: Any) -> None:
    if path.exists() is False:
        path.mkdir()
    with path.joinpath(file_name).open(mode=mode) as file:
        LOGGER.debug("<%s.%s> | Wrote data to file %s located at: %s", __name__, "write_data_to_file", path, file_name)
        if isinstance(data, bytes):
            file.write(data.decode(encoding="utf-8"))
        elif isinstance(data, (dict, list)):
            file.write(json.dumps(data, indent=4, **kwargs))
        else:
            file.write(data)
    LOGGER.info(
        "<%s.%s> | File write successful to path: %s ",
        __name__,
        "write_data_to_file",
        path.joinpath(file_name).as_posix(),
    )


class LogHandler:
    cur_log: Path

    def __init__(self, level: int = logging.INFO) -> None:
        self.path: Path = Path(__file__).parent.joinpath("logs")
        if self.path.exists() is False:
            self.path.mkdir()
        self.cur_log: Path = Path(__file__).parent.joinpath("logs/log.log")

        logging.basicConfig(
            level=level,
            format="%(asctime)s [%(threadName)s] [%(levelname)s]  %(message)s",
            datefmt="%m/%d/%Y %I:%M:%S %p",
            handlers=[
                logging.StreamHandler(stream=sys.stdout),
                TimedRotatingFileHandler(
                    filename=Path.as_posix(self=self.path) + "/log.log",
                    when="midnight",
                    atTime=datetime.datetime.min.time(),
                    backupCount=4,
                    encoding="utf-8",
                    utc=True,
                ),
            ],
        )


class Launcher(Namespace):
    local: bool
    radarr: bool
    build: bool
    info: bool
    debug: bool
    upgrade: Optional[bool]


_parser = argparse.ArgumentParser(description="Local arg parse for Python Package development")
_parser.add_argument("-local", help="Run our local_test() function", default=False, required=False, action="store_true")
_parser.add_argument("-radarr", help="Run our radarr_test() function", default=False, required=False, action="store_true")
_parser.add_argument("-build", help="Run our build() function", default=False, required=False, action="store_true")
# uv sync -n --upgrade-package foo
_parser.add_argument("--upgrade", help="Run `uv sync -n --upgrade-package package_name`")
_parser.add_argument("-info", help="Set the logging level to `INFO`.", default=False, required=False, action="store_true")
_parser.add_argument("-debug", help="Set the logging level to `DEBUG`.", default=False, required=False, action="store_true")
_parsed_args: Launcher = _parser.parse_known_args()[0]

# Logging section.
LOGGER.name = "Local Logging - "
if _parsed_args.info:
    LogHandler(level=logging.INFO)
elif _parsed_args.debug:
    LogHandler(level=logging.DEBUG)


# Any specific handling of launch args.
# Update `Launcher` class with new args and type def.
stime: float = time()
if _parsed_args.upgrade:
    LOGGER.info("Running uv sync upgrade. | Package: %s", _parsed_args.upgrade)
    subprocess.run(f"uv sync -n --upgrade-package {_parsed_args.upgrade}", check=False)  # noqa: S603
    LOGGER.info("Completed in %s seconds...", format(time() - stime, ".3f"))

if _parsed_args.local:
    LOGGER.info("Running local_test()...")
    with contextlib.suppress(KeyboardInterrupt, RuntimeError, asyncio.CancelledError):
        asyncio.run(local_test())
    LOGGER.info("Completed in %s seconds...", format(time() - stime, ".3f"))

if _parsed_args.radarr:
    LOGGER.info("Running radarr_test()...")
    with contextlib.suppress(KeyboardInterrupt, RuntimeError, asyncio.CancelledError):
        asyncio.run(radarr_test())
    LOGGER.info("Completed in %s seconds...", format(time() - stime, ".3f"))

if _parsed_args.build:
    LOGGER.info("Build...")
    with contextlib.suppress(KeyboardInterrupt, RuntimeError, asyncio.CancelledError):
        asyncio.run(build())
    LOGGER.info("Completed in %s seconds...", format(time() - stime, ".3f"))
