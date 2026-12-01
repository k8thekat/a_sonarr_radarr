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

# The captures are the raw answers. We call `_request()` because the public methods parse them.
# pyright: reportPrivateUsage=false

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import re
from typing import Any, Optional, cast

from neko_devkit import write_data_to_file

from a_sonarr_radarr import RadarrAPI, SonarrAPI, SonarrError
from local import RESPONSE_PATH, arr_ini_load

LOGGER: logging.Logger = logging.getLogger(__name__)

# Sonarr and Radarr send a password as this text, we save the other secrets the same way.
MASK: str = "********"
# A provider setting with this `privacy` has its `value` masked.
PRIVATE_FIELDS: tuple[str, ...] = ("apiKey", "password", "userName")
# A key carried inside a URL, eg. `apikey=` in the download link of a release.
SECRET_PARAMETER: re.Pattern[str] = re.compile(
    pattern=r"((?:[a-z_]*api_?key|passkey|authkey|torrent_pass|rsskey|token|password)=)([^&\s\"']+)",
    flags=re.IGNORECASE,
)
# The endpoints Sonarr and Radarr share: the file label, the path and if its list is cut to two entries.
SHARED_ENDPOINTS: tuple[tuple[str, str, bool], ...] = (
    ("downloadclient", "downloadclient", True),
    ("indexer", "indexer", True),
    ("mediamanagement", "config/mediamanagement", False),
    ("naming", "config/naming", False),
    ("qualitydefinition", "qualitydefinition", True),
    ("customformat", "customformat", True),
    ("command", "command", True),
)


def scrub(data: Any) -> Any:
    """Mask the secrets inside a response.

    - A provider setting marked private, or named like a secret, has its `value` replaced with `********`.
    - A key inside a URL keeps its name and loses its value, eg. `apikey=********`.

    Parameters
    ----------
    data : :class:`Any`
        The decoded response, or a part of the response.

    Returns
    -------
    :class:`Any`
        A copy of `data` with the secrets masked.

    """
    if isinstance(data, dict):
        entry: dict[str, Any] = dict(cast("dict[str, Any]", data))
        name: str = str(entry.get("name", "")).lower()
        # `fields` on an indexer or a download client is a list of these `name` and `value` settings.
        private: bool = entry.get("privacy") in PRIVATE_FIELDS or name in ("apikey", "password", "username", "passkey", "cookie")
        if private is True and isinstance(entry.get("value"), str) and entry["value"]:
            entry["value"] = MASK

        return {key: scrub(data=value) for key, value in entry.items()}

    if isinstance(data, list):
        return [scrub(data=value) for value in cast("list[Any]", data)]
    if isinstance(data, str):
        return SECRET_PARAMETER.sub(repl=rf"\g<1>{MASK}", string=data)
    return data


def save(client: SonarrAPI, label: str, data: Any) -> None:
    """Write a response into `.responses/` as `<service>_<label>.json`, with its secrets masked.

    Parameters
    ----------
    client : :class:`SonarrAPI`
        The client the response came from, its class picks the `sonarr` or `radarr` prefix.
    label : :class:`str`
        The name of the capture, eg. `indexer`.
    data : :class:`Any`
        The decoded response.

    Raises
    ------
    RuntimeError
        If the API key of the instance is still in the response after masking.

    """
    service: str = type(client).__name__.removesuffix("API").lower()
    file_name: str = f"{service}_{label}.json"
    cleaned: Any = scrub(data=data)
    # Our last guard, the key of the instance itself must never reach a file.
    if client._api_key and client._api_key in json.dumps(cleaned):
        msg = f"The API key is inside the `{label}` response, the capture was not saved."
        raise RuntimeError(msg)

    # `write_data_to_file()` logs the path it wrote.
    write_data_to_file(file_name=file_name, data=cleaned, path=RESPONSE_PATH, indent=2, ensure_ascii=False)


async def capture(
    client: SonarrAPI,
    label: str,
    path: str,
    *,
    sample: bool = True,
    timeout: Optional[float] = None,  # noqa: ASYNC109 # `_request()` takes the number, the same as `releases()`.
    **params: Any,
) -> Any:
    """Read an endpoint with a `GET` and save the response.

    Parameters
    ----------
    client : :class:`SonarrAPI`
        The client to read from.
    label : :class:`str`
        The name of the capture, eg. `indexer`.
    path : :class:`str`
        The path under `/api/v3`, eg. `config/naming`.
    sample : :class:`bool`, optional
        If a list, or the `records` of a page, is cut to its first two entries, by default True.
    timeout : :class:`Optional[float]`, optional
        The timeout in seconds, by default None for the timeout of the client.
    **params : :class:`Any`
        The query parameters.

    Returns
    -------
    :class:`Any`
        The whole response, or None when the request failed or came back empty.

    """
    try:
        res: Any = await client._request("GET", path, params=params or None, timeout=timeout)
    except SonarrError as error:
        LOGGER.warning("<%s> | Skipped | Path: %s | Error: %s", "capture", path, error)
        return None

    if not res:
        LOGGER.warning("<%s> | Skipped, the response is empty | Path: %s", "capture", path)
        return None

    data: Any = res
    if sample is True and isinstance(res, list):
        data = cast("list[Any]", res)[:2]
    elif sample is True and isinstance(res.get("records"), list):
        data = {**res, "records": res["records"][:2]}

    save(client=client, label=label, data=data)
    return cast("Any", res)


async def capture_all(client: SonarrAPI, *, release: bool = False) -> None:
    """Capture the reference responses of a Sonarr or a Radarr instance.

    Each request is a `GET`, which leaves the instance as it was.

    Parameters
    ----------
    client : :class:`SonarrAPI`
        The client to read from, a :class:`RadarrAPI` skips the Sonarr-only endpoints.
    release : :class:`bool`, optional
        If the releases of a missing episode or movie are captured as well, by default False.
        - This runs an interactive search, which asks each indexer of the instance.

    """
    is_radarr: bool = isinstance(client, RadarrAPI)
    for label, path, sample in SHARED_ENDPOINTS:
        await capture(client=client, label=label, path=path, sample=sample)
    await capture(client=client, label="log", path="log", page=1, pageSize=2, sortKey="time", sortDirection="descending")

    # History keeps a different `data` per event. We take a record of each event and save them as a single page.
    includes: dict[str, str] = dict.fromkeys(client._history_include_params, "true")
    history: dict[str, Any] = {}
    records: list[dict[str, Any]] = []
    for event, number in client._history_events.items():
        res: dict[str, Any] = await client._request("GET", "history", params={"page": 1, "pageSize": 1, "eventType": number, **includes})
        history = history or {key: value for key, value in res.items() if key != "records"}
        if res["records"]:
            records.append(res["records"][0])
            continue

        LOGGER.warning("<%s> | No history record | Event: %s", "capture_all", event.value)

    save(client=client, label="history", data={**history, "records": records})

    missing_params: dict[str, Any] = {"page": 1, "pageSize": 5, "monitored": "true"}
    if is_radarr is False:
        missing_params["includeSeries"] = "true"
    missing: Optional[dict[str, Any]] = await capture(client=client, label="wanted_missing", path="wanted/missing", **missing_params)
    if release is True and missing is not None:
        # A search can come back empty. We try the next missing entry, three at most.
        id_param: str = "movieId" if is_radarr else "episodeId"
        for entry in missing["records"][:3]:
            if await capture(client=client, label="release", path="release", timeout=300, **{id_param: entry["id"]}) is not None:
                break

    if is_radarr is True:
        return

    await capture(client=client, label="releaseprofile", path="releaseprofile")

    # The title of a past grab is a real release name for the parser.
    for entry in records:
        if entry.get("sourceTitle"):
            await capture(client=client, label="parse", path="parse", sample=False, title=entry["sourceTitle"])
            break

    library: list[dict[str, Any]] = await client._request("GET", "series")
    for series in library:
        if series.get("statistics", {}).get("episodeFileCount", 0) > 1:
            await capture(client=client, label="episode", path="episode", seriesId=series["id"], includeEpisodeFile="true")
            await capture(client=client, label="episodefile", path="episodefile", seriesId=series["id"])
            break

    # `manualimport` answers for a finished download only, and fails with a 500 on any other.
    queue: dict[str, Any] = await client._request("GET", "queue", params={"page": 1, "pageSize": 1000})
    waiting: list[str] = []
    for entry in queue["records"]:
        if entry.get("trackedDownloadState") == "importPending" and entry.get("downloadId") not in waiting:
            waiting.append(entry["downloadId"])

    for download_id in waiting[:5]:
        if await capture(client=client, label="manualimport", path="manualimport", downloadId=download_id, filterExistingFiles="false"):
            break


async def main(release: bool = False) -> None:
    """Capture the reference responses of the Sonarr and the Radarr instance in `.local.ini`.

    Parameters
    ----------
    release : :class:`bool`, optional
        If the releases of a missing episode and movie are captured as well, by default False.

    """
    url, api_key, url_base = arr_ini_load(section="SONARR")
    async with SonarrAPI(base_url=url, api_key=api_key, url_base=url_base) as sonarr:
        await capture_all(client=sonarr, release=release)

    url, api_key, url_base = arr_ini_load(section="RADARR")
    async with RadarrAPI(base_url=url, api_key=api_key, url_base=url_base) as radarr:
        await capture_all(client=radarr, release=release)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    _parser = argparse.ArgumentParser(description="Capture reference responses from a live Sonarr and Radarr into `.responses/`.")
    _parser.add_argument(
        "-release",
        help="Capture `release` too, an interactive search that asks each indexer.",
        default=False,
        required=False,
        action="store_true",
    )
    asyncio.run(main(release=_parser.parse_args().release))
