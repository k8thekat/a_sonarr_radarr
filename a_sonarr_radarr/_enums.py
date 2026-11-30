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

from enum import IntEnum, StrEnum

__all__ = (
    "CommandName",
    "CoverType",
    "HistoryEvent",
    "MonitorType",
    "SeriesStatus",
    "SeriesType",
    "SignalRAction",
    "SignalRMessage",
    "SignalRMessageType",
)


class SeriesStatus(StrEnum):
    """The lifecycle of a show as TVDB reports it; `status` on a series."""

    continuing = "continuing"
    ended = "ended"
    upcoming = "upcoming"
    deleted = "deleted"


class SeriesType(StrEnum):
    """How Sonarr parses episode numbering for a series; changing it re-interprets every release."""

    standard = "standard"
    daily = "daily"
    anime = "anime"


class MonitorType(StrEnum):
    """`addOptions.monitor` - which episodes are monitored the moment a series is added.

    .. note::
        `none` still adds the series, it just monitors nothing; it is not the same as not adding it.

    """

    all = "all"
    future = "future"
    missing = "missing"
    existing = "existing"
    recent = "recent"
    pilot = "pilot"
    first_season = "firstSeason"
    last_season = "lastSeason"
    latest_season = "latestSeason"
    monitor_specials = "monitorSpecials"
    unmonitor_specials = "unmonitorSpecials"
    none = "none"
    skip = "skip"


class CoverType(StrEnum):
    """`coverType` on an entry in a series' `images` array."""

    unknown = "unknown"
    poster = "poster"
    banner = "banner"
    fanart = "fanart"
    screenshot = "screenshot"
    headshot = "headshot"
    clearlogo = "clearlogo"


class CommandName(StrEnum):
    """Names accepted by `POST /api/v3/command`; only the ones this wrapper triggers are listed."""

    # Sonarr
    series_search = "SeriesSearch"
    season_search = "SeasonSearch"
    episode_search = "EpisodeSearch"
    refresh_series = "RefreshSeries"
    rescan_series = "RescanSeries"
    missing_episode_search = "MissingEpisodeSearch"
    manual_import = "ManualImport"

    # Radarr
    movies_search = "MoviesSearch"
    refresh_movie = "RefreshMovie"
    rescan_movie = "RescanMovie"
    missing_movies_search = "MissingMoviesSearch"


class HistoryEvent(StrEnum):
    """`eventType` on a history record, what Sonarr or Radarr did with a release or a file.

    .. note::
        Both apps also list a `downloadIgnored` event. It is left out until an instance has sent it.

    """

    grabbed = "grabbed"
    download_folder_imported = "downloadFolderImported"
    download_failed = "downloadFailed"

    # Sonarr
    episode_file_deleted = "episodeFileDeleted"
    episode_file_renamed = "episodeFileRenamed"

    # Radarr
    movie_file_deleted = "movieFileDeleted"
    movie_file_renamed = "movieFileRenamed"


class SignalRMessageType(IntEnum):
    """Frame types in the SignalR JSON protocol.

    Only `invocation`, `ping` and `close` are ever seen on Sonarr's hub, but the rest are here so an
    unexpected frame logs as a name rather than a bare integer.
    """

    invocation = 1
    stream_item = 2
    completion = 3
    stream_invocation = 4
    cancel_invocation = 5
    ping = 6
    close = 7


class SignalRMessage(StrEnum):
    """The `name` on a `receiveMessage` body - what part of Sonarr changed.

    Taken from Sonarr's own `SignalRConnector.js`, which routes on exactly these strings. The three
    containing a `/` are why this is a value lookup rather than an attribute one.
    """

    series = "series"
    episode = "episode"
    episode_file = "episodefile"
    movie = "movie"
    movie_file = "moviefile"
    queue = "queue"
    queue_details = "queue/details"
    queue_status = "queue/status"
    calendar = "calendar"
    command = "command"
    health = "health"
    root_folder = "rootfolder"
    tag = "tag"
    version = "version"
    indexer = "indexer"
    import_list = "importlist"
    download_client = "downloadclient"
    metadata = "metadata"
    notification = "notification"
    quality_definition = "qualitydefinition"
    system_task = "system/task"
    wanted_cutoff = "wanted/cutoff"
    wanted_missing = "wanted/missing"


class SignalRAction(StrEnum):
    """The `action` on a `receiveMessage` body - what happened to the resource.

    `sync` carries no `resource`; it means "your copy is stale, fetch it again" and is what Sonarr
    sends after a bulk edit rather than one message per row.
    """

    created = "created"
    updated = "updated"
    deleted = "deleted"
    sync = "sync"
