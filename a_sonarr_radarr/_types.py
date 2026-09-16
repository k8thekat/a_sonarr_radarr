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

from typing import Any, NotRequired, Required, TypedDict

__all__ = (
    "AddOptions",
    "AlternateTitle",
    "CommandPayload",
    "DiskSpacePayload",
    "EpisodeFilePayload",
    "EpisodePayload",
    "ErrorPayload",
    "HealthPayload",
    "ImagePayload",
    "LanguagePayload",
    "QualityProfilePayload",
    "QueuePage",
    "QueueRecordPayload",
    "RatingsPayload",
    "RootFolderPayload",
    "SeasonPayload",
    "SeasonStatistics",
    "SeriesPayload",
    "SeriesStatistics",
    "SignalRBody",
    "SignalRFrame",
    "SignalRMessageBody",
    "SignalRNegotiation",
    "SystemStatusPayload",
    "ValidationFailure",
)


class ErrorPayload(TypedDict, total=False):
    """The body from a non-validation error response; Sonarr wraps a reason in a ``message`` key."""

    message: str


class ValidationFailure(TypedDict):
    """One entry in the array Sonarr answers a rejected write with."""

    propertyName: NotRequired[str]
    errorMessage: NotRequired[str]
    severity: NotRequired[str]
    errorCode: NotRequired[str]


class ImagePayload(TypedDict):
    """An entry in a series' `images` array.

    .. warning::
        `url` is a path on the Sonarr host and needs the API key to fetch; `remoteUrl` points at
        TVDB's CDN and is the only one usable in a Discord embed.

    """

    coverType: str
    url: NotRequired[str]
    remoteUrl: NotRequired[str]


class LanguagePayload(TypedDict):
    id: int
    name: str


class RatingsPayload(TypedDict):
    votes: int
    value: float


class AlternateTitle(TypedDict):
    title: str
    seasonNumber: NotRequired[int]
    sceneSeasonNumber: NotRequired[int]


class SeasonStatistics(TypedDict):
    episodeFileCount: int
    episodeCount: int
    totalEpisodeCount: int
    sizeOnDisk: int
    percentOfEpisodes: float
    releaseGroups: NotRequired[list[str]]
    previousAiring: NotRequired[str]
    nextAiring: NotRequired[str]


class SeasonPayload(TypedDict):
    seasonNumber: int
    monitored: bool
    statistics: NotRequired[SeasonStatistics]
    images: NotRequired[list[ImagePayload]]


class SeriesStatistics(TypedDict):
    """Library-only totals; a `series/lookup` result has these zeroed or absent."""

    seasonCount: int
    episodeFileCount: int
    episodeCount: int
    totalEpisodeCount: int
    sizeOnDisk: int
    percentOfEpisodes: float
    releaseGroups: NotRequired[list[str]]


class AddOptions(TypedDict):
    """`addOptions` on the add body; absent on every response, which is why it is its own dict."""

    monitor: str
    searchForMissingEpisodes: bool
    searchForCutoffUnmetEpisodes: NotRequired[bool]
    ignoreEpisodesWithFiles: NotRequired[bool]
    ignoreEpisodesWithoutFiles: NotRequired[bool]


class SeriesPayload(TypedDict):
    """The shape returned by `/series`, `/series/{id}` and `/series/lookup`.

    The same dict is also what gets POSTed back to add - Sonarr's own UI takes a lookup result,
    overwrites the local settings keys and sends the whole thing, so nearly everything is
    `NotRequired` rather than optional-typed.
    """

    id: Required[int]
    title: Required[str]
    tvdbId: Required[int]
    titleSlug: Required[str]
    sortTitle: NotRequired[str]
    cleanTitle: NotRequired[str]
    status: NotRequired[str]
    ended: NotRequired[bool]
    overview: NotRequired[str]
    network: NotRequired[str]
    airTime: NotRequired[str]
    year: NotRequired[int]
    runtime: NotRequired[int]
    certification: NotRequired[str]
    genres: NotRequired[list[str]]
    tags: NotRequired[list[int]]
    images: NotRequired[list[ImagePayload]]
    seasons: NotRequired[list[SeasonPayload]]
    alternateTitles: NotRequired[list[AlternateTitle]]
    originalLanguage: NotRequired[LanguagePayload]
    ratings: NotRequired[RatingsPayload]
    statistics: NotRequired[SeriesStatistics]
    hasFile: NotRequired[bool]  # Radarr only; a movie has at most one file, where Sonarr counts episode files
    firstAired: NotRequired[str]
    lastAired: NotRequired[str]
    previousAiring: NotRequired[str]
    nextAiring: NotRequired[str]
    added: NotRequired[str]
    imdbId: NotRequired[str]
    tvRageId: NotRequired[int]
    tvMazeId: NotRequired[int]
    tmdbId: NotRequired[int]
    seriesType: NotRequired[str]
    monitored: NotRequired[bool]
    monitorNewItems: NotRequired[str]
    seasonFolder: NotRequired[bool]
    useSceneNumbering: NotRequired[bool]
    path: NotRequired[str]
    rootFolderPath: NotRequired[str]
    qualityProfileId: NotRequired[int]
    languageProfileId: NotRequired[int]
    addOptions: NotRequired[AddOptions]


class EpisodeFilePayload(TypedDict):
    """One file on disk, as `/episodefile` returns it and as an `episodefile` hub message carries it.

    `quality` nests the resolved quality one level further down under its own `quality` key, alongside
    a `revision`; only the inner `name` is worth surfacing, so the rest is left to be read off `_raw`.
    """

    id: Required[int]
    seriesId: NotRequired[int]
    seasonNumber: NotRequired[int]
    relativePath: NotRequired[str]
    path: NotRequired[str]
    size: NotRequired[int]
    dateAdded: NotRequired[str]
    releaseGroup: NotRequired[str]
    quality: NotRequired[dict[str, Any]]
    mediaInfo: NotRequired[dict[str, Any]]
    languages: NotRequired[list[LanguagePayload]]
    qualityCutoffNotMet: NotRequired[bool]


class EpisodePayload(TypedDict):
    """The shape returned by `/episode` and `/episode/{id}`, and carried by an `episode` hub message.

    `episodeFile` is only populated when the episode was requested with `includeEpisodeFile`; an
    unaired or unimported episode has no file at all, so the key is absent rather than `null`.
    """

    id: Required[int]
    seriesId: Required[int]
    tvdbId: NotRequired[int]
    episodeFileId: NotRequired[int]
    seasonNumber: Required[int]
    episodeNumber: Required[int]
    absoluteEpisodeNumber: NotRequired[int]
    title: NotRequired[str]
    airDate: NotRequired[str]
    airDateUtc: NotRequired[str]
    overview: NotRequired[str]
    hasFile: NotRequired[bool]
    monitored: NotRequired[bool]
    runtime: NotRequired[int]
    finaleType: NotRequired[str]
    episodeFile: NotRequired[EpisodeFilePayload]


class QualityProfilePayload(TypedDict):
    id: int
    name: str
    upgradeAllowed: NotRequired[bool]
    cutoff: NotRequired[int]
    items: NotRequired[list[dict[str, Any]]]


class RootFolderPayload(TypedDict):
    id: int
    path: str
    accessible: NotRequired[bool]
    freeSpace: NotRequired[int]
    unmappedFolders: NotRequired[list[dict[str, Any]]]


class QueueRecordPayload(TypedDict):
    """One active or stalled download.

    `size` and `sizeleft` are bytes; the difference is what has landed, which is the only way to get a
    progress figure - Sonarr does not send a percentage.
    """

    id: int
    seriesId: NotRequired[int]
    episodeId: NotRequired[int]
    title: NotRequired[str]
    status: NotRequired[str]
    size: NotRequired[float]
    sizeleft: NotRequired[float]
    timeleft: NotRequired[str]
    estimatedCompletionTime: NotRequired[str]
    trackedDownloadStatus: NotRequired[str]
    trackedDownloadState: NotRequired[str]
    downloadClient: NotRequired[str]
    protocol: NotRequired[str]
    indexer: NotRequired[str]
    errorMessage: NotRequired[str]
    quality: NotRequired[dict[str, Any]]
    statusMessages: NotRequired[list[dict[str, Any]]]


class QueuePage(TypedDict):
    """`GET /queue` is the one paginated endpoint this wrapper touches."""

    page: int
    pageSize: int
    totalRecords: int
    sortKey: NotRequired[str]
    sortDirection: NotRequired[str]
    records: list[QueueRecordPayload]


class SystemStatusPayload(TypedDict, total=False):
    version: str
    buildTime: str
    appName: str
    instanceName: str
    branch: str
    osName: str
    osVersion: str
    runtimeVersion: str
    isDocker: bool
    isProduction: bool
    startTime: str
    appData: str
    urlBase: str


class HealthPayload(TypedDict, total=False):
    """One row from `GET /health`; an empty array means Sonarr is happy."""

    source: str
    type: str
    message: str
    wikiUrl: str


class DiskSpacePayload(TypedDict, total=False):
    path: str
    label: str
    freeSpace: int
    totalSpace: int


class CommandPayload(TypedDict, total=False):
    """The accepted-command receipt from `POST /command`; `status` is `queued` at this point."""

    id: int
    name: str
    commandName: str
    status: str
    queued: str
    started: str
    trigger: str


class SignalRNegotiation(TypedDict, total=False):
    """The answer to `POST /signalr/messages/negotiate`.

    `connectionToken` is what the websocket URL wants; `connectionId` is only echoed back for logging,
    and on `negotiateVersion: 0` servers it is the token as well.
    """

    connectionId: str
    connectionToken: str
    negotiateVersion: int
    availableTransports: list[dict[str, Any]]
    error: str


class SignalRMessageBody(TypedDict, total=False):
    """The nested `body` of a hub message: the action and, except on a `sync`, the changed resource.

    `resource` is the whole updated object - a series body is a `SeriesPayload` - which is what lets a
    cache update itself without a follow-up request. It is absent on a `sync`.
    """

    action: str
    resource: dict[str, Any]


class SignalRBody(TypedDict, total=False):
    """The single argument Sonarr passes to `receiveMessage`.

    Only `name` and `body` sit at the top level; the action and resource are nested one level down
    under `body` (see :class:`SignalRMessageBody`).
    """

    name: str
    body: SignalRMessageBody


class SignalRFrame(TypedDict, total=False):
    """A decoded SignalR frame, before the `receiveMessage` argument is unwrapped."""

    type: int
    target: str
    invocationId: str
    arguments: list[SignalRBody]
    error: str
    allowReconnect: bool
