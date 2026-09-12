"""Worked examples of the three things this library is for: reading, adding and listening."""

import asyncio
import logging
from typing import Any

from a_sonarr_radarr import (
    Advisory,
    MonitorType,
    QualityProfile,
    RootFolder,
    Series,
    SignalRAction,
    SignalRMessage,
    SonarrAPI,
    SystemStatus,
)

LOGGER: logging.Logger = logging.getLogger(__name__)
BASE_URL = "http://localhost:8989"
API_KEY = ""  # Settings -> General -> Security.


# First as a context manager; `connect()` is the handshake, nothing is requested before it.
async def context_sample() -> None:
    """Connect, check the running version and read the library."""
    async with SonarrAPI(base_url=BASE_URL, api_key=API_KEY) as sonarr:
        status: SystemStatus = await sonarr.connect()
        print(status.version, status.app_name)

        # The running version against the known-vulnerable table. Costs no request; `connect()`
        # already fetched the status this reads.
        safe: bool
        advisories: list[Advisory]
        safe, advisories = sonarr.check_version()
        print("patched:", safe)
        for advisory in advisories:
            print(advisory.cve, advisory.severity, advisory.summary)

        # Un-paginated on Sonarr's side, so the first call is the expensive one; after that the hub
        # keeps the cache honest and this is free.
        library: list[Series] = await sonarr.library()
        print(len(library), "series")


async def add_sample() -> None:
    """Search for a series and add it, without a context manager."""
    sonarr = SonarrAPI(base_url=BASE_URL, api_key=API_KEY)
    await sonarr.connect()

    # `find` searches the cached library and never leaves the process; `lookup` asks Sonarr to search
    # TVDB for something not added yet.
    owned: list[Series] = await sonarr.find(term="Frieren")
    candidates: list[Series] = await sonarr.lookup(term="Frieren")
    print([series.title for series in owned], [series.in_library for series in candidates])

    profiles: list[QualityProfile] = await sonarr.quality_profiles()
    folders: list[RootFolder] = await sonarr.root_folders()

    # The lookup result goes back as-is with the local settings written over it; rebuilding the
    # payload by hand is how metadata fields get dropped.
    added: Series = await sonarr.add_series(
        candidates[0],
        quality_profile_id=profiles[0].id,
        root_folder_path=folders[0].path,
        monitor=MonitorType.all,
    )
    print(added.id, added.title)

    # Only a session this library made is its to close, so this is safe either way.
    await sonarr.close()


async def listen_sample() -> None:
    """The hub pushes series, file, queue and health events; the cache updates itself regardless.

    The library normalises the raw hub action first, so `created` means a genuine add or import, an
    upgrade stays `updated`, and a grab or health warning arrives as a `created` on its own message.
    """

    async def on_event(name: SignalRMessage, action: SignalRAction, resource: dict[str, Any]) -> None:
        if name in {SignalRMessage.series, SignalRMessage.movie} and action is SignalRAction.created:
            print("Added:", resource.get("title"))
        elif name is SignalRMessage.queue and action is SignalRAction.created:
            print("Grab:", resource.get("title"))
        elif name is SignalRMessage.health and action is SignalRAction.created:
            print("Health:", resource.get("source"), resource.get("message"))

    async with SonarrAPI(base_url=BASE_URL, api_key=API_KEY) as sonarr:
        await sonarr.connect()
        await sonarr.listen(callback=on_event)
        # `listen` returns once the hub is subscribed; the listener runs until `close()`.
        await asyncio.sleep(300)


if __name__ == "__main__":
    asyncio.run(context_sample())
