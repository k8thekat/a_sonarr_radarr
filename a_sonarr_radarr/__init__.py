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

__title__ = "a_sonarr_radarr"
__author__ = "k8thekat"
__license__ = "GNU"
__version__ = "1.2.0.dev3"
__credits__ = "The Sonarr and Radarr teams"

import asyncio
import logging
import time
from typing import TYPE_CHECKING, Any, ClassVar, Literal, NamedTuple, Optional, Self

import aiohttp

from ._enums import *
from ._enums import CommandName, HistoryEvent, MonitorType, SignalRAction, SignalRMessage
from .advisories import ADVISORIES, MINIMUM_SAFE, UNCHECKED, Advisory, Version, affecting, verdict
from .errors import SonarrAuthError, SonarrConnectionError, SonarrError, SonarrNotFoundError, SonarrValidationError
from .modules import (
    Command,
    CustomFormat,
    DiskSpace,
    DownloadClient,
    Episode,
    EpisodeFile,
    Health,
    HistoryRecord,
    Indexer,
    LogRecord,
    ManualImportItem,
    MediaManagement,
    ParseResult,
    QualityDefinition,
    QualityProfile,
    QueueRecord,
    Release,
    ReleaseProfile,
    RootFolder,
    Season,
    Series,
    SystemStatus,
    to_size,
)
from .signalr import RadarrSignalR, SignalRClient, SonarrSignalR

if TYPE_CHECKING:
    import types
    from collections.abc import Awaitable, Callable
    from typing import Union

    from ._types import (
        CommandPayload,
        CustomFormatPayload,
        DiskSpacePayload,
        DownloadClientPayload,
        EpisodePayload,
        ErrorPayload,
        HealthPayload,
        HistoryPage,
        HistoryRecordPayload,
        IndexerPayload,
        LogPage,
        LogRecordPayload,
        ManualImportFile,
        ManualImportPayload,
        MediaManagementPayload,
        MissingMoviePage,
        MissingPage,
        ParsePayload,
        QualityDefinitionPayload,
        QualityProfilePayload,
        QueuePage,
        QueueRecordPayload,
        ReleasePayload,
        ReleaseProfilePayload,
        RootFolderPayload,
        SeriesPayload,
        SystemStatusPayload,
        ValidationFailure,
    )

    EventCallback = Callable[[SignalRMessage, SignalRAction, dict[str, Any]], Awaitable[None]]

    ResponseDataAlias = Union[
        SystemStatusPayload,
        SeriesPayload,
        list[SeriesPayload],
        EpisodePayload,
        list[EpisodePayload],
        QualityProfilePayload,
        list[QualityProfilePayload],
        RootFolderPayload,
        list[RootFolderPayload],
        QueuePage,
        MissingPage,
        MissingMoviePage,
        list[ReleasePayload],
        list[IndexerPayload],
        list[DownloadClientPayload],
        list[ManualImportPayload],
        HistoryPage,
        MediaManagementPayload,
        list[ReleaseProfilePayload],
        list[CustomFormatPayload],
        list[QualityDefinitionPayload],
        ParsePayload,
        LogPage,
        CommandPayload,
        HealthPayload,
        list[HealthPayload],
        DiskSpacePayload,
        list[DiskSpacePayload],
    ]

    # The decoded body from a *failed* response. A 400 carries an array of `ValidationFailure` dicts,
    # other error statuses carry an `ErrorPayload` with a `message` key, and the `str` fallback covers
    # a body that was not valid JSON.
    _ErrorBody = Union[list[ValidationFailure], ErrorPayload, str, None]

LOGGER = logging.getLogger(__name__)


class VersionInfo(NamedTuple):
    major: int
    minor: int
    revision: int
    release_level: Literal["release", "development"]


version_info: VersionInfo = VersionInfo(major=1, minor=2, revision=0, release_level="development")


__all__ = (
    "ADVISORIES",
    "MINIMUM_SAFE",
    "UNCHECKED",
    "Advisory",
    "Command",
    "CommandName",
    "CoverType",
    "CustomFormat",
    "DiskSpace",
    "DownloadClient",
    "Episode",
    "EpisodeFile",
    "Health",
    "HistoryEvent",
    "HistoryRecord",
    "Indexer",
    "LogRecord",
    "ManualImportItem",
    "MediaManagement",
    "MonitorType",
    "ParseResult",
    "QualityDefinition",
    "QualityProfile",
    "QueueRecord",
    "RadarrAPI",
    "Release",
    "ReleaseProfile",
    "RootFolder",
    "Season",
    "Series",
    "SeriesStatus",
    "SeriesType",
    "SignalRAction",
    "SignalRMessage",
    "SonarrAPI",
    "SonarrAuthError",
    "SonarrConnectionError",
    "SonarrError",
    "SonarrNotFoundError",
    "SonarrValidationError",
    "SystemStatus",
    "Version",
    "affecting",
    "to_size",
    "verdict",
)

# `GET /series` is un-paginated, so a large library is several MB of JSON per call. The cache below is
# what makes a command cheap; these are only the ceilings for when nothing has invalidated it.
LIBRARY_TTL: float = 900.0

# Quality profiles and root folders change when a person edits settings, which the hub tells us about,
# so this only exists to catch an edit made while the listener was down.
SETTINGS_TTL: float = 3600.0

DEFAULT_PORT: int = 8989
DEFAULT_RADARR_PORT: int = 7878
DEFAULT_TIMEOUT: float = 30.0

# `GET /release` waits on each indexer before it answers, which takes far longer than a normal request.
RELEASE_TIMEOUT: float = 180.0

# aiohttp-client-cache reads `expire_after=0` as "do not store this". Sonarr answers are either live
# state or a write, and this wrapper keeps its own cache with hub invalidation, so an HTTP cache in
# front of it would only serve a stale library that nothing can invalidate.
_DO_NOT_CACHE: int = 0


class SonarrAPI:
    """An async client for the Sonarr v3 API, with a library cache the SignalR hub keeps honest.

    The cache is the point of this class. `GET /series` returns the entire library in one un-paginated
    response, so a command that calls it per invocation is paying megabytes for data that changes a few
    times a day. Subscribing to the hub instead means an edit, an import or a delete updates one entry
    in place, and the full fetch only happens at load or after the listener has been away.

    .. note::
        Call :meth:`connect` before use and :meth:`close` on teardown, or use the class as an async
        context manager, which does both.

    Attributes
    ----------
    base_url : :class:`str`
        The instance root, without a trailing slash.
    listener : :class:`Optional[SignalRClient]`
        The hub listener, once :meth:`listen` has been called.

    """

    # Overridden by RadarrAPI to hit the right endpoints, default port, hub messages and query params.
    _default_port: ClassVar[int] = DEFAULT_PORT
    _library_resource: ClassVar[str] = "series"
    _queue_include_param: ClassVar[str] = "includeSeries"
    _queue_unknown_param: ClassVar[str] = "includeUnknownSeriesItems"
    _delete_exclusion_param: ClassVar[str] = "addImportListExclusion"
    _history_include_params: ClassVar[tuple[str, ...]] = ("includeSeries", "includeEpisode")
    _history_id_param: ClassVar[str] = "seriesIds"
    # The number `GET /history` filters an event by, each read off a live Sonarr 4.0.20.
    _history_events: ClassVar[dict[HistoryEvent, int]] = {
        HistoryEvent.grabbed: 1,
        HistoryEvent.download_folder_imported: 3,
        HistoryEvent.download_failed: 4,
        HistoryEvent.episode_file_deleted: 5,
        HistoryEvent.episode_file_renamed: 6,
    }
    _hub_library_message: ClassVar[SignalRMessage] = SignalRMessage.series
    _hub_file_message: ClassVar[SignalRMessage] = SignalRMessage.episode_file
    _hub_file_id_key: ClassVar[str] = "seriesId"
    _signalr_class: ClassVar[type[SignalRClient]] = SonarrSignalR

    def __init__(
        self,
        base_url: str,
        api_key: str,
        session: Optional[aiohttp.ClientSession] = None,
        *,
        url_base: str = "",
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        """Build the client. No request is made until something asks for data.

        Parameters
        ----------
        base_url : :class:`str`
            The instance root, eg `http://localhost:8989`. A bare host gets the default port added.
        api_key : :class:`str`
            The key from Settings → General → Security.
        session : :class:`Optional[aiohttp.ClientSession]`, optional
            A session to borrow, by default `None`, in which case one is created and owned here.
        url_base : :class:`str`, optional
            Sonarr's own URL base setting, when it is served under a sub-path, by default `""`.
        timeout : :class:`float`, optional
            Per-request timeout in seconds, by default 30.

        """
        self.base_url: str = self._normalise(base_url)
        self._api_key: str = api_key
        self._url_base: str = f"/{url_base.strip('/')}" if url_base.strip("/") else ""
        self._timeout: aiohttp.ClientTimeout = aiohttp.ClientTimeout(total=timeout)

        self._session: Optional[aiohttp.ClientSession] = session
        # Only a session we made is ours to close; borrowing the bot's and closing it would take every
        # other cog's HTTP down with this one.
        self._owns_session: bool = session is None
        # An `aiohttp_client_cache.CachedSession` quietly stores GETs on disk, which for a live library
        # is worse than no cache at all. Detected rather than imported, so this stays dependency free.
        self._cache_aware: bool = hasattr(session, "disabled")

        self.listener: Optional[SignalRClient] = None
        self._event_callbacks: list[EventCallback] = []
        # Kept so `check_version` can answer without a request; refreshed by every `system_status` read.
        self._status: Optional[SystemStatus] = None

        self._series_cache: dict[int, Series] = {}
        self._series_fetched: float = 0.0
        self._profiles_cache: list[QualityProfile] = []
        self._profiles_fetched: float = 0.0
        self._folders_cache: list[RootFolder] = []
        self._folders_fetched: float = 0.0
        # Guards the library refresh; four autocompletes firing at once should cause one fetch, not four.
        self._library_lock: asyncio.Lock = asyncio.Lock()

        # A grab and a health change reach us only as a bodyless `sync`, so the hub cannot say which
        # item is new. These are the baselines each `sync` is diffed against; the first read after a
        # connect seeds the baseline rather than reporting the whole queue as freshly grabbed.
        self._queue_ids: set[int] = set()
        self._queue_seeded: bool = False
        self._health_keys: set[str] = set()
        self._health_seeded: bool = False

    @classmethod
    def _normalise(cls, base_url: str) -> str:
        """Returns the base URL with a scheme, without a trailing slash, and with the default port when bare."""
        url: str = base_url.strip().rstrip("/")
        if not url.startswith(("http://", "https://")):
            url = f"http://{url}"
        # A host with no port at all almost certainly means the default; a host with a path is left alone.
        host: str = url.split("://", 1)[1]
        if ":" not in host and "/" not in host:
            url = f"{url}:{cls._default_port}"
        return url

    async def __aenter__(self) -> Self:
        await self.connect()
        return self

    async def __aexit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc_value: Optional[BaseException],
        traceback: Optional[types.TracebackType],
    ) -> None:
        await self.close()

    @property
    def session(self) -> aiohttp.ClientSession:
        """Returns the session, creating one on first use when none was supplied."""
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession()
            self._owns_session = True
            self._cache_aware = False
            LOGGER.debug("<%s.%s> | Created a local session", type(self).__name__, "session")
        return self._session

    @property
    def api_url(self) -> str:
        """Returns the v3 API root."""
        return f"{self.base_url}{self._url_base}/api/v3"

    async def connect(self) -> SystemStatus:
        """Prove the URL and the key are both right, and warm the caches an add depends on.

        Returns
        -------
        :class:`SystemStatus`
            Sonarr's own version and build information.

        Raises
        ------
        SonarrAuthError
            The API key was refused.
        SonarrConnectionError
            Sonarr could not be reached at all.

        """
        status: SystemStatus = await self.system_status()
        LOGGER.info(
            "<%s.%s> | Connected | Instance: %s | Version: %s | Docker: %s",
            type(self).__name__,
            "connect",
            status.instance_name,
            status.version,
            status.is_docker,
        )
        # Checked on every connect rather than on request, so an instance that is behind says so in the
        # log at start-up instead of waiting for somebody to ask.
        self.check_version(status=status)
        await self.quality_profiles()
        await self.root_folders()
        return status

    def check_version(self, status: Optional[SystemStatus] = None) -> tuple[bool, list[Advisory]]:
        """Test the running version against the published Sonarr advisories.

        .. warning::
            A pass means the build is past every fix in :data:`ADVISORIES` - it is not a clean bill of
            health. :class:`Advisory` carries what each flaw allows, and :data:`UNCHECKED` lists the
            advisories no version number can settle.

        Parameters
        ----------
        status : :class:`Optional[SystemStatus]`, optional
            A status already in hand, by default `None`, which uses the one cached from :meth:`connect`.

        Returns
        -------
        :class:`tuple[bool, list[Advisory]]`
            Whether the version passed, and the advisories that applied if it did not.

        """
        subject: Optional[SystemStatus] = status if status is not None else self._status
        if status is not None:
            self._status = status
        if subject is None:
            return verdict(version=None)

        # Docker and the `osName` are the only platform hints Sonarr gives, and the Windows-only
        # advisory has to be reported rather than dropped when neither settles it.
        on_windows: Optional[bool] = None
        if subject.is_docker:
            on_windows = False
        elif subject.os_name:
            on_windows = subject.os_name.casefold().startswith("win")

        return verdict(version=Version.parse(subject.version), on_windows=on_windows)

    async def close(self) -> None:
        """Stop the listener and release the session, if this client owns one."""
        if self.listener is not None:
            await self.listener.stop()
            self.listener = None
        if self._owns_session and self._session is not None and not self._session.closed:
            await self._session.close()
        LOGGER.debug("<%s.%s> | Closed", type(self).__name__, "close")

    # ---------------------------------------------------------------------------
    # Requests
    # ---------------------------------------------------------------------------

    def _safe(self, url: str) -> str:
        """Returns a URL safe to log; the key never travels in one, but a caller could have put it there."""
        return url.replace(self._api_key, "<api_key>") if self._api_key else url

    async def _request(
        self,
        method: Literal["GET", "POST", "PUT", "DELETE"],
        path: str,
        *,
        params: Optional[dict[str, Any]] = None,
        json_body: Optional[dict[str, Any]] = None,
        timeout: Optional[float] = None,  # noqa: ASYNC109 # aiohttp needs the number, `asyncio.timeout()` can't raise its limit.
    ) -> Any:
        """Make one request against the v3 API and return its decoded body.

        The key goes in `X-Api-Key` and never in the query string. Sonarr accepts `?apikey=`, but that
        writes the key into the access log of every proxy on the path, and into Sonarr's own.

        The concrete return is one of the members of :data:`ResponseDataAlias`; the signature stays
        ``Any`` because ``aiohttp`` hands us an untyped JSON decode, and pyright strict won't narrow a
        ``Union | Any`` to a specific TypedDict member without explicit key checks - but every caller
        already annotates the result with the exact payload type it expects.

        Parameters
        ----------
        method : :class:`Literal["GET", "POST", "PUT", "DELETE"]`
            The HTTP verb.
        path : :class:`str`
            The path below `/api/v3`, with or without a leading slash.
        params : :class:`Optional[dict[str, Any]]`, optional
            Query parameters, by default `None`.
        json_body : :class:`Optional[dict[str, Any]]`, optional
            A JSON object to send as the request body, by default `None`.
        timeout : :class:`Optional[float]`, optional
            The timeout in seconds for this request only, by default `None` for the client's timeout.

        Returns
        -------
        :data:`ResponseDataAlias`
            The decoded response, or `None` for the empty body a `DELETE` answers with.

        Raises
        ------
        SonarrAuthError
            A `401` or `403`.
        SonarrNotFoundError
            A `404`.
        SonarrValidationError
            A `400`, carrying whatever Sonarr objected to.
        SonarrConnectionError
            The request never got an answer.
        SonarrError
            Any other unexpected status.

        """
        url: str = f"{self.api_url}/{path.lstrip('/')}"
        headers: dict[str, str] = {"X-Api-Key": self._api_key, "Accept": "application/json"}
        request_timeout: aiohttp.ClientTimeout = self._timeout
        if timeout is not None:
            request_timeout = aiohttp.ClientTimeout(total=timeout)

        options: dict[str, Any] = {"params": params, "json": json_body, "headers": headers, "timeout": request_timeout}
        if self._cache_aware:
            options["expire_after"] = _DO_NOT_CACHE

        try:
            async with self.session.request(method=method, url=url, **options) as response:
                # A 204 or an empty 200 is a normal answer to a delete; asking it for JSON is not.
                body = None
                if response.status != 204 and response.content_length != 0:
                    try:
                        body = await response.json(content_type=None)
                    except ValueError:
                        body = await response.text()

                if response.status in {200, 201, 202, 204}:
                    return body
                raise self._error(status=response.status, url=url, body=body)
        except aiohttp.ClientError as error:
            raise SonarrConnectionError(self._safe(url), str(error)) from error
        except TimeoutError as error:
            raise SonarrConnectionError(self._safe(url), f"The request timed out after {request_timeout.total}s.") from error

    def _error(self, status: int, url: str, body: _ErrorBody) -> SonarrError:
        """Returns the exception a refused response deserves, for the caller to raise."""
        safe: str = self._safe(url)
        if status in {401, 403}:
            return SonarrAuthError(status, safe, "The API key was refused; check Settings → General → Security.")
        if status == 404:
            return SonarrNotFoundError(status, safe, "Sonarr has no such resource.")
        if status == 400 and isinstance(body, list):
            return SonarrValidationError(status, safe, body)
        reason: str = body.get("message", "") if isinstance(body, dict) else str(body)[:200]
        return SonarrError(status, safe, reason or "No reason given.")

    # ---------------------------------------------------------------------------
    # System
    # ---------------------------------------------------------------------------

    async def system_status(self) -> SystemStatus:
        """Return Sonarr's version and build information."""
        payload: SystemStatusPayload = await self._request("GET", "system/status")
        self._status = SystemStatus(data=payload)
        return self._status

    async def health(self) -> list[Health]:
        """Return Sonarr's outstanding health warnings; an empty list is the good case."""
        payload: list[HealthPayload] = await self._request("GET", "health")
        return [Health(data=entry) for entry in payload]

    async def disk_space(self) -> list[DiskSpace]:
        """Return free and total space for every mount Sonarr can see."""
        payload: list[DiskSpacePayload] = await self._request("GET", "diskspace")
        return [DiskSpace(data=entry) for entry in payload]

    async def logs(self, *, level: Optional[str] = None, limit: int = 250, page_size: int = 250) -> list[LogRecord]:
        """Return the newest lines of Sonarr's own log.

        Reads `GET /log` a page at a time until `limit` lines are read or the log runs out.

        .. note::
            Checked against a live Sonarr only.

        Parameters
        ----------
        level : :class:`Optional[str]`, optional
            Only return lines at this level or above, by default `None` for every line.
            - `warn` returns the warnings and the errors.
        limit : :class:`int`, optional
            The most lines to return, by default 250.
        page_size : :class:`int`, optional
            How many lines to ask for per request, by default 250.

        Returns
        -------
        :class:`list[LogRecord]`
            The log lines, newest first.

        """
        params: dict[str, Any] = {"page": 1, "pageSize": page_size, "sortKey": "time", "sortDirection": "descending"}
        if level is not None:
            params["level"] = level

        parsed: list[LogRecord] = []
        total: int = 1
        while len(parsed) < min(limit, total):
            payload: LogPage = await self._request("GET", "log", params=params)
            records: list[LogRecordPayload] = payload.get("records", [])
            # An empty page means the log was cleared while we were reading it.
            if not records:
                break

            parsed.extend([LogRecord(data=entry) for entry in records])
            total = payload.get("totalRecords", 0)
            params["page"] += 1

        return parsed[:limit]

    async def history(
        self,
        *,
        event: Optional[HistoryEvent] = None,
        series_id: Optional[int] = None,
        download_id: Optional[str] = None,
        include_series: bool = True,
        limit: int = 250,
        page_size: int = 250,
    ) -> list[HistoryRecord]:
        """Return the newest events of the history, the grabs, imports, failed downloads and file changes.

        Reads `GET /history` a page at a time until `limit` events are read or the history runs out.

        .. note::
            On :class:`RadarrAPI` the events are about movies, `series_id` takes the ID of a movie and
            :attr:`HistoryRecord.series` holds the movie.

        Parameters
        ----------
        event : :class:`Optional[HistoryEvent]`, optional
            Only return this kind of event, by default `None` for every event.
        series_id : :class:`Optional[int]`, optional
            Only return the events of this series, by default `None` for every series.
        download_id : :class:`Optional[str]`, optional
            Only return the events of this download, by default `None`.
            - The ID is :attr:`QueueRecord.download_id`, a grab and its import share it.
        include_series : :class:`bool`, optional
            If `True`, :attr:`HistoryRecord.series` and :attr:`HistoryRecord.episode` are populated, by default True.
        limit : :class:`int`, optional
            The most events to return, by default 250.
        page_size : :class:`int`, optional
            How many events to ask for per request, by default 250.

        Returns
        -------
        :class:`list[HistoryRecord]`
            The events, newest first.

        Raises
        ------
        ValueError
            If `event` names something this app never records, such as `movie_file_deleted` on Sonarr.

        """
        params: dict[str, Any] = {"page": 1, "pageSize": page_size, "sortKey": "date", "sortDirection": "descending"}
        for name in self._history_include_params:
            params[name] = str(include_series).lower()
        if event is not None:
            if event not in self._history_events:
                msg = f"`{event.value}` is not a history event of {type(self).__name__}."
                raise ValueError(msg)
            params["eventType"] = self._history_events[event]
        if series_id is not None:
            params[self._history_id_param] = series_id
        if download_id is not None:
            params["downloadId"] = download_id

        parsed: list[HistoryRecord] = []
        total: int = 1
        while len(parsed) < min(limit, total):
            payload: HistoryPage = await self._request("GET", "history", params=params)
            records: list[HistoryRecordPayload] = payload.get("records", [])
            # An empty page means the history was cleared while we were reading it.
            if not records:
                break

            parsed.extend([HistoryRecord(data=entry) for entry in records])
            total = payload.get("totalRecords", 0)
            params["page"] += 1

        return parsed[:limit]

    # ---------------------------------------------------------------------------
    # Library
    # ---------------------------------------------------------------------------

    async def library(self, *, force: bool = False) -> list[Series]:
        """Return every series Sonarr has, from cache when the cache is warm.

        Parameters
        ----------
        force : :class:`bool`, optional
            Refetch even when the cache is fresh, by default False.

        Returns
        -------
        :class:`list[Series]`
            The library, sorted by sort title.

        """
        async with self._library_lock:
            stale: bool = (time.monotonic() - self._series_fetched) > LIBRARY_TTL
            if force or stale or not self._series_cache:
                payload: list[SeriesPayload] = await self._request("GET", self._library_resource)
                self._series_cache = {entry.get("id", 0): Series(data=entry) for entry in payload}
                self._series_fetched = time.monotonic()
                LOGGER.info("<%s.%s> | Library refreshed | Count: %s", type(self).__name__, "library", len(self._series_cache))
        return sorted(self._series_cache.values(), key=lambda series: series.sort_title)

    async def get_series(self, series_id: int, *, force: bool = False) -> Optional[Series]:
        """Return one series by its Sonarr id.

        Served from the cache when possible; a miss falls through to `GET /series/{id}` rather than
        refetching the whole library for one row.

        Parameters
        ----------
        series_id : :class:`int`
            Sonarr's internal id, not the TVDB id.
        force : :class:`bool`, optional
            Skip the cache and ask Sonarr, by default False.

        Returns
        -------
        :class:`Optional[Series]`
            The series, or `None` when Sonarr no longer has it.

        """
        if not force:
            cached: Optional[Series] = self._series_cache.get(series_id)
            if cached is not None:
                return cached
        try:
            payload: SeriesPayload = await self._request("GET", f"{self._library_resource}/{series_id}")
        except SonarrNotFoundError:
            self._series_cache.pop(series_id, None)
            return None
        series: Series = Series(data=payload)
        self._series_cache[series.id] = series
        return series

    async def episodes(self, series_id: int, *, include_episode_file: bool = True) -> list[Episode]:
        """Return every episode of a series, ordered by season then episode number.

        Uncached; episode state moves on every import, and the whole point of asking is to see the
        current picture rather than one from before the file landed.

        .. note::
            Sonarr only. Radarr manages movies, which have no episodes, so calling this on
            :class:`RadarrAPI` reaches an endpoint Radarr does not serve.

        Parameters
        ----------
        series_id : :class:`int`
            Sonarr's internal series id, not the TVDB id.
        include_episode_file : :class:`bool`, optional
            Embed the file backing each episode so :attr:`Episode.file` is populated, by default True.

        Returns
        -------
        :class:`list[Episode]`
            The series' episodes, specials included, in airing order.

        """
        params: dict[str, Any] = {"seriesId": series_id, "includeEpisodeFile": str(include_episode_file).lower()}
        payload: list[EpisodePayload] = await self._request("GET", "episode", params=params)
        parsed: list[Episode] = [Episode(data=entry) for entry in payload]
        return sorted(parsed, key=lambda episode: (episode.season_number, episode.episode_number))

    async def get_episode(self, episode_id: int, *, include_episode_file: bool = True) -> Optional[Episode]:
        """Return one episode by its Sonarr id.

        This is the lookup an `episodefile` import event needs: the file resource carries the ids of the
        episodes it satisfied, and each one resolves here to the season, number and title a notification
        wants to name.

        .. note::
            Sonarr only; see :meth:`episodes`.

        Parameters
        ----------
        episode_id : :class:`int`
            Sonarr's internal episode id, not the episode number.
        include_episode_file : :class:`bool`, optional
            Embed the backing file so :attr:`Episode.file` is populated, by default True.

        Returns
        -------
        :class:`Optional[Episode]`
            The episode, or `None` when Sonarr no longer has it.

        """
        params: dict[str, Any] = {"includeEpisodeFile": str(include_episode_file).lower()}
        try:
            payload: EpisodePayload = await self._request("GET", f"episode/{episode_id}", params=params)
        except SonarrNotFoundError:
            return None
        return Episode(data=payload)

    async def missing(self, *, monitored: bool = True, include_series: bool = True, page_size: int = 250) -> list[Episode]:
        """Return the episodes that have aired and have no file.

        Reads `GET /wanted/missing` a page at a time until Sonarr has no more to give.

        .. note::
            :meth:`RadarrAPI.missing` returns the missing movies.

        Parameters
        ----------
        monitored : :class:`bool`, optional
            If `True`, only monitored episodes are returned, by default True.
            - `False` returns the unmonitored episodes instead, Sonarr never returns both.
        include_series : :class:`bool`, optional
            If `True`, :attr:`Episode.series` is populated on each episode, by default True.
        page_size : :class:`int`, optional
            How many episodes to ask for per request, by default 250.

        Returns
        -------
        :class:`list[Episode]`
            The missing episodes, in the order Sonarr lists them.

        """
        params: dict[str, Any] = {
            "page": 1,
            "pageSize": page_size,
            "monitored": str(monitored).lower(),
            "includeSeries": str(include_series).lower(),
        }
        parsed: list[Episode] = []
        total: int = 1
        while len(parsed) < total:
            payload: MissingPage = await self._request("GET", "wanted/missing", params=params)
            records: list[EpisodePayload] = payload.get("records", [])
            # An empty page means the list shrank while we were reading it.
            if not records:
                break

            parsed.extend([Episode(data=entry) for entry in records])
            total = payload.get("totalRecords", 0)
            params["page"] += 1

        LOGGER.debug("<%s.%s> | Missing episodes read | Count: %s", type(self).__name__, "missing", len(parsed))
        return parsed

    async def find(self, term: str, *, limit: int = 25) -> list[Series]:
        """Search the *cached library* for a series by title.

        This is the autocomplete path; it never leaves the process. Use :meth:`lookup` to search TVDB
        for something not yet added.

        Parameters
        ----------
        term : :class:`str`
            A case-insensitive substring of the title.
        limit : :class:`int`, optional
            How many to return, by default 25 - Discord's ceiling for choices and select options.

        Returns
        -------
        :class:`list[Series]`
            Matches, titles that start with the term first.

        """
        needle: str = term.strip().casefold()
        library: list[Series] = await self.library()
        if not needle:
            return library[:limit]

        starts: list[Series] = []
        contains: list[Series] = []
        for series in library:
            title: str = series.title.casefold()
            if title.startswith(needle):
                starts.append(series)
            elif needle in title:
                contains.append(series)
        return (starts + contains)[:limit]

    async def lookup(self, term: str, *, limit: int = 25) -> list[Series]:
        """Search TVDB through Sonarr's metadata proxy for a series to add.

        Results already in the library come back with a real `id`, so :attr:`Series.in_library` tells a
        caller whether adding is even on offer.

        Parameters
        ----------
        term : :class:`str`
            A title, or an id term such as `tvdb:121361`.
        limit : :class:`int`, optional
            How many to return, by default 25.

        Returns
        -------
        :class:`list[Series]`
            Results in Sonarr's own relevance order.

        """
        payload: list[SeriesPayload] = await self._request("GET", f"{self._library_resource}/lookup", params={"term": term})
        return [Series(data=entry) for entry in payload[:limit]]

    async def add_series(
        self,
        series: Series,
        *,
        quality_profile_id: int,
        root_folder_path: str,
        monitor: MonitorType = MonitorType.all,
        series_type: Optional[str] = None,
        season_folder: bool = True,
        search_for_missing: bool = True,
        tags: Optional[list[int]] = None,
    ) -> Series:
        """Add a series from a lookup result.

        Sends the lookup payload back with the local settings written over it, which is what Sonarr's
        own UI does - the metadata Sonarr needs is already in the result, and rebuilding it by hand is
        how fields get dropped.

        Parameters
        ----------
        series : :class:`Series`
            A result from :meth:`lookup`.
        quality_profile_id : :class:`int`
            From :meth:`quality_profiles`.
        root_folder_path : :class:`str`
            From :meth:`root_folders`.
        monitor : :class:`MonitorType`, optional
            Which episodes to monitor on add, by default :attr:`MonitorType.all`.
        series_type : :class:`Optional[str]`, optional
            Override the parsing mode, by default `None`, which keeps what the lookup said.
        season_folder : :class:`bool`, optional
            Store each season in its own folder, by default True.
        search_for_missing : :class:`bool`, optional
            Start searching as soon as it is added, by default True.
        tags : :class:`Optional[list[int]]`, optional
            Tag ids to apply, by default `None`.

        Returns
        -------
        :class:`Series`
            The created series, now with a real id.

        Raises
        ------
        SonarrValidationError
            Sonarr refused it - most often because it is already in the library.

        """
        body: dict[str, Any] = dict(series.to_json())
        body.update(
            {
                "qualityProfileId": quality_profile_id,
                "rootFolderPath": root_folder_path,
                "monitored": monitor is not MonitorType.none,
                "seasonFolder": season_folder,
                "tags": tags if tags is not None else [],
                "addOptions": {
                    "monitor": monitor.value,
                    "searchForMissingEpisodes": search_for_missing,
                    "searchForCutoffUnmetEpisodes": False,
                },
            }
        )
        if series_type is not None:
            body["seriesType"] = series_type
        # A lookup result carries `id: 0`; leaving it in makes Sonarr read the POST as an edit of a row
        # that does not exist.
        body.pop("id", None)

        payload: SeriesPayload = await self._request("POST", self._library_resource, json_body=body)
        added: Series = Series(data=payload)
        self._series_cache[added.id] = added
        LOGGER.info("<%s.%s> | Added | Title: %s | Id: %s", type(self).__name__, "add_series", added.title, added.id)
        return added

    async def delete_series(self, series_id: int, *, delete_files: bool = False, add_exclusion: bool = False) -> None:
        """Remove a series from the library.

        Parameters
        ----------
        series_id : :class:`int`
            Sonarr's internal id.
        delete_files : :class:`bool`, optional
            Also delete what is on disk, by default False.
        add_exclusion : :class:`bool`, optional
            Stop import lists from adding it back, by default False.

        .. warning::
            `delete_files` is not recoverable through Sonarr; it removes the series folder.

        """
        params: dict[str, str] = {
            "deleteFiles": str(delete_files).lower(),
            self._delete_exclusion_param: str(add_exclusion).lower(),
        }
        await self._request("DELETE", f"{self._library_resource}/{series_id}", params=params)
        self._series_cache.pop(series_id, None)
        LOGGER.info(
            "<%s.%s> | Removed | Id: %s | Files deleted: %s",
            type(self).__name__,
            "delete_series",
            series_id,
            delete_files,
        )

    # ---------------------------------------------------------------------------
    # Settings and status
    # ---------------------------------------------------------------------------

    async def quality_profiles(self, *, force: bool = False) -> list[QualityProfile]:
        """Return the quality profiles an add can choose between."""
        if force or not self._profiles_cache or (time.monotonic() - self._profiles_fetched) > SETTINGS_TTL:
            payload: list[QualityProfilePayload] = await self._request("GET", "qualityprofile")
            self._profiles_cache = [QualityProfile(data=entry) for entry in payload]
            self._profiles_fetched = time.monotonic()
        return self._profiles_cache

    async def root_folders(self, *, force: bool = False) -> list[RootFolder]:
        """Return the root folders an add can write into."""
        if force or not self._folders_cache or (time.monotonic() - self._folders_fetched) > SETTINGS_TTL:
            payload: list[RootFolderPayload] = await self._request("GET", "rootfolder")
            self._folders_cache = [RootFolder(data=entry) for entry in payload]
            self._folders_fetched = time.monotonic()
        return self._folders_cache

    async def quality_definitions(self) -> list[QualityDefinition]:
        """Return the size limits of each quality, in megabytes per minute of runtime.

        .. note::
            Checked against a live Sonarr only.

        """
        payload: list[QualityDefinitionPayload] = await self._request("GET", "qualitydefinition")
        return [QualityDefinition(data=entry) for entry in payload]

    async def custom_formats(self) -> list[CustomFormat]:
        """Return the custom formats a quality profile can score.

        .. note::
            Checked against a live Sonarr only.

        """
        payload: list[CustomFormatPayload] = await self._request("GET", "customformat")
        return [CustomFormat(data=entry) for entry in payload]

    async def release_profiles(self) -> list[ReleaseProfile]:
        """Return the release profiles, the terms a release title must or must not hold.

        .. note::
            Sonarr only. Calling this on :class:`RadarrAPI` raises :class:`NotImplementedError`.

        """
        payload: list[ReleaseProfilePayload] = await self._request("GET", "releaseprofile")
        return [ReleaseProfile(data=entry) for entry in payload]

    async def indexers(self) -> list[Indexer]:
        """Return the indexers Sonarr searches.

        :attr:`Indexer.settings` leaves out an indexer's API key.

        .. note::
            Checked against a live Sonarr only.

        """
        payload: list[IndexerPayload] = await self._request("GET", "indexer")
        return [Indexer(data=entry) for entry in payload]

    async def download_clients(self) -> list[DownloadClient]:
        """Return the download clients Sonarr sends a grabbed release to.

        :attr:`DownloadClient.settings` leaves out a client's password.
        """
        payload: list[DownloadClientPayload] = await self._request("GET", "downloadclient")
        return [DownloadClient(data=entry) for entry in payload]

    async def media_management(self) -> MediaManagement:
        """Return the settings under Settings > Media Management.

        They say how a file is imported, and whether a replaced file goes to a recycle bin.
        """
        payload: MediaManagementPayload = await self._request("GET", "config/mediamanagement")
        return MediaManagement(data=payload)

    async def queue(self, *, page_size: int = 50, include_series: bool = True, include_unknown: bool = False) -> list[QueueRecord]:
        """Return what Sonarr is downloading or importing right now.

        Never cached - a queue that is a minute old is worse than no queue, and it is the one endpoint
        the hub sends a message for on nearly every change.

        Reads `GET /queue` a page at a time until Sonarr has no more to give.

        Parameters
        ----------
        page_size : :class:`int`, optional
            How many records to ask for per request, by default 50.
        include_series : :class:`bool`, optional
            Ask Sonarr to embed the series on each record, by default True.
        include_unknown : :class:`bool`, optional
            Also return the downloads Sonarr could not match to a series, by default False.
            - :attr:`QueueRecord.series_id` is 0 on those records.

        Returns
        -------
        :class:`list[QueueRecord]`
            The current queue.

        """
        params: dict[str, Any] = {
            "page": 1,
            "pageSize": page_size,
            self._queue_include_param: str(include_series).lower(),
            self._queue_unknown_param: str(include_unknown).lower(),
        }
        parsed: list[QueueRecord] = []
        total: int = 1
        while len(parsed) < total:
            payload: QueuePage = await self._request("GET", "queue", params=params)
            records: list[QueueRecordPayload] = payload.get("records", [])
            # An empty page means the queue shrank while we were reading it.
            if not records:
                break

            parsed.extend([QueueRecord(data=entry) for entry in records])
            total = payload.get("totalRecords", 0)
            params["page"] += 1

        return parsed

    async def delete_queue_item(
        self,
        queue_id: int,
        *,
        remove_from_client: bool = True,
        blocklist: bool = False,
        skip_redownload: bool = False,
        change_category: bool = False,
    ) -> None:
        """Remove one record from the queue.

        A season pack is a single download with a record per episode. Removing a record of the pack
        removes the download, and the pack's other records go with it.

        .. warning::
            `remove_from_client` also deletes the download and its data from the download client.
            That is not recoverable through Sonarr.

        Parameters
        ----------
        queue_id : :class:`int`
            The ID of the queue record, :attr:`QueueRecord.id`.
        remove_from_client : :class:`bool`, optional
            Also remove the download and its data from the download client, by default True.
        blocklist : :class:`bool`, optional
            Stop Sonarr from grabbing this release again, by default False.
        skip_redownload : :class:`bool`, optional
            With `blocklist`, stop Sonarr from searching for a replacement, by default False.
        change_category : :class:`bool`, optional
            Move the download to the client's post-import category in place of removing it, by default False.
            - Used when `remove_from_client` is False and the client has a post-import category set.

        Raises
        ------
        SonarrNotFoundError
            If the queue has no record with this ID.

        """
        params: dict[str, str] = {
            "removeFromClient": str(remove_from_client).lower(),
            "blocklist": str(blocklist).lower(),
            "skipRedownload": str(skip_redownload).lower(),
            "changeCategory": str(change_category).lower(),
        }
        await self._request("DELETE", f"queue/{queue_id}", params=params)
        LOGGER.info(
            "<%s.%s> | Removed | Id: %s | Removed from client: %s | Blocklisted: %s",
            type(self).__name__,
            "delete_queue_item",
            queue_id,
            remove_from_client,
            blocklist,
        )

    async def releases(
        self,
        *,
        episode_id: Optional[int] = None,
        series_id: Optional[int] = None,
        season_number: Optional[int] = None,
        timeout: float = RELEASE_TIMEOUT,  # noqa: ASYNC109 # aiohttp needs the number, `asyncio.timeout()` can't raise its limit.
    ) -> list[Release]:
        """Return what the indexers have for an episode or a season, with Sonarr's verdict on each release.

        This is the search behind the Interactive Search button. Nothing is grabbed.
        :attr:`Release.rejections` holds the reasons Sonarr would not grab a release by itself.

        .. note::
            :meth:`RadarrAPI.releases` searches for a movie, and takes a `movie_id`.

        .. warning::
            One call can take a minute or more, because Sonarr waits on each indexer before it answers.

        Parameters
        ----------
        episode_id : :class:`Optional[int]`, optional
            The Sonarr ID of the episode to search for, by default `None`.
        series_id : :class:`Optional[int]`, optional
            The Sonarr ID of the series to search a season of, by default `None`.
            - Used together with `season_number`, and ignored when `episode_id` is given.
        season_number : :class:`Optional[int]`, optional
            The season to search for, by default `None`.
        timeout : :class:`float`, optional
            The timeout in seconds for the search, by default :data:`RELEASE_TIMEOUT`.

        Returns
        -------
        :class:`list[Release]`
            The releases, in the order Sonarr ranks them.

        Raises
        ------
        ValueError
            If neither `episode_id` nor both `series_id` and `season_number` were given.
        SonarrConnectionError
            If the search ran longer than `timeout`.

        """
        params: dict[str, Any]
        if episode_id is not None:
            params = {"episodeId": episode_id}
        elif series_id is not None and season_number is not None:
            params = {"seriesId": series_id, "seasonNumber": season_number}
        else:
            msg = "You must provide an `episode_id`, or a `series_id` with a `season_number`."
            raise ValueError(msg)

        payload: list[ReleasePayload] = await self._request("GET", "release", params=params, timeout=timeout)
        return [Release(data=entry) for entry in payload]

    async def parse(self, title: str) -> ParseResult:
        """Return how Sonarr reads a release title, without a search.

        The result holds the quality and episode numbers Sonarr read out of the title, the series
        the title matched in the library, and the custom formats the title falls under.
        :attr:`ParseResult.parsed` is `False` for a title the parser can't read.

        .. note::
            Sonarr only. Calling this on :class:`RadarrAPI` raises :class:`NotImplementedError`.

        Parameters
        ----------
        title : :class:`str`
            The release title to read.

        Returns
        -------
        :class:`ParseResult`
            What Sonarr made of the title.

        """
        payload: ParsePayload = await self._request("GET", "parse", params={"title": title})
        return ParseResult(data=payload)

    async def manual_import(self, download_id: str, *, filter_existing: bool = False) -> list[ManualImportItem]:
        """Return the files inside a finished download, with the series and episodes Sonarr matched each file to.

        This is the list behind the Manual Import button of a queue record. It imports no file.
        :attr:`ManualImportItem.rejections` holds the reasons Sonarr did not import a file by itself.

        .. note::
            Sonarr only. Calling this on :class:`RadarrAPI` raises :class:`NotImplementedError`.

        Parameters
        ----------
        download_id : :class:`str`
            The ID of the download, :attr:`QueueRecord.download_id`.
        filter_existing : :class:`bool`, optional
            If `True`, leave out the files that are already in the library, by default False.

        Returns
        -------
        :class:`list[ManualImportItem]`
            The files of the download.

        Raises
        ------
        SonarrError
            If the download is still downloading. Sonarr 4.0.20 answers that with a 500.

        """
        params: dict[str, str] = {"downloadId": download_id, "filterExistingFiles": str(filter_existing).lower()}
        payload: list[ManualImportPayload] = await self._request("GET", "manualimport", params=params)
        return [ManualImportItem(data=entry) for entry in payload]

    async def import_files(self, items: list[ManualImportItem], *, import_mode: Literal["auto", "move", "copy"] = "auto") -> Command:
        """Import the files of a finished download as the series and episodes Sonarr matched them to.

        Queues the `ManualImport` command, the work runs afterwards on Sonarr's task queue.
        A file is imported in spite of its :attr:`ManualImportItem.rejections`.

        .. warning::
            Importing over an episode that has a file deletes the old file. Without a recycle bin
            that is not recoverable, see :attr:`MediaManagement.recycle_bin`.

        .. note::
            Sonarr only. Calling this on :class:`RadarrAPI` raises :class:`NotImplementedError`.

        Parameters
        ----------
        items : :class:`list[ManualImportItem]`
            The files to import, from :meth:`manual_import`.
        import_mode : :class:`Literal["auto", "move", "copy"]`, optional
            How the file reaches the library, by default `auto`.
            - `auto` copies or hardlinks a torrent that is still seeding, and moves any other download.

        Returns
        -------
        :class:`Command`
            The receipt of the queued import.

        Raises
        ------
        ValueError
            If `items` is empty, or if Sonarr matched a file in it to no series or to no episode.

        """
        if not items:
            msg = "You must provide a file or more to import."
            raise ValueError(msg)

        files: list[ManualImportFile] = [item.to_import() for item in items]
        body: dict[str, Any] = {"name": CommandName.manual_import.value, "files": files, "importMode": import_mode}
        payload: CommandPayload = await self._request("POST", "command", json_body=body)
        LOGGER.info("<%s.%s> | Queued | Files: %s | Mode: %s", type(self).__name__, "import_files", len(files), import_mode)
        return Command(data=payload)

    async def send_command(self, name: CommandName, **fields: Any) -> Command:
        """Queue one of Sonarr's own commands.

        Parameters
        ----------
        name : :class:`CommandName`
            The command to run.
        **fields : :class:`Any`
            Command specific keys, eg `seriesId` for a series search.

        Returns
        -------
        :class:`Command`
            The receipt; the work runs afterwards on Sonarr's task queue.

        """
        body: dict[str, Any] = {"name": name.value, **fields}
        payload: CommandPayload = await self._request("POST", "command", json_body=body)
        LOGGER.info("<%s.%s> | Queued | Command: %s | Fields: %s", type(self).__name__, "send_command", name.value, fields)
        return Command(data=payload)

    async def search_series(self, series_id: int) -> Command:
        """Ask Sonarr to search every monitored episode of a series."""
        return await self.send_command(CommandName.series_search, seriesId=series_id)

    async def refresh_series(self, series_id: int) -> Command:
        """Ask Sonarr to refresh a series' metadata and rescan its folder."""
        return await self.send_command(CommandName.refresh_series, seriesId=series_id)

    # ---------------------------------------------------------------------------
    # SignalR
    # ---------------------------------------------------------------------------

    async def listen(self, callback: Optional[EventCallback] = None) -> None:
        """Start the hub listener, so the cache maintains itself.

        Every message updates the cache first, then reaches the callbacks. A consumer therefore never
        sees an event that describes a change the cache has not already applied.

        .. note::
            The library is warmed before the listener starts, because :attr:`SignalRAction.created` is
            synthesised from "an id we have not cached before"; without a baseline the first `updated`
            for every existing entry would be mistaken for a fresh add.

        Parameters
        ----------
        callback : :class:`Optional[EventCallback]`, optional
            Awaited after each message, by default `None`. Register more with :meth:`subscribe`.

        """
        if callback is not None:
            self.subscribe(callback=callback)
        # A failure here is non-fatal; the cache stays cold and fills from the hub, at the cost of the
        # first few `updated` messages reading as adds until every id has been seen once.
        if not self._series_cache:
            try:
                await self.library()
            except SonarrError:
                LOGGER.debug("<%s.%s> | Library warm failed; add-detection baseline is cold", type(self).__name__, "listen")
        if self.listener is None:
            self.listener = self._signalr_class(
                base_url=self.base_url,
                api_key=self._api_key,
                session=self.session,
                callback=self._on_event,
                url_base=self._url_base,
            )
        await self.listener.start()

    def subscribe(self, callback: EventCallback) -> None:
        """Register a callback for hub messages."""
        if callback not in self._event_callbacks:
            self._event_callbacks.append(callback)

    def unsubscribe(self, callback: EventCallback) -> None:
        """Remove a previously registered callback."""
        if callback in self._event_callbacks:
            self._event_callbacks.remove(callback)

    @property
    def listening(self) -> bool:
        """Whether the hub listener is currently connected."""
        return self.listener is not None and self.listener.connected

    async def _on_event(self, name: SignalRMessage, action: SignalRAction, resource: dict[str, Any]) -> None:
        """Apply a hub message to the cache, sort out what its action really means, then fan it out.

        Sonarr and Radarr never send `created`; an add, an edit and a stats refresh all arrive as
        `updated`, and a grab or health change arrives only as a bodyless `sync`. This is where that
        raw stream is turned into the actions a subscriber can key on.
        """
        effective_action: SignalRAction = action
        if name is self._hub_library_message:
            # A library id we have never cached is an add, since the hub has no `created` of its own.
            if action is SignalRAction.updated and resource.get("id", 0) not in self._series_cache:
                effective_action = SignalRAction.created
            self._apply_series(action=action, resource=resource)
        elif name is self._hub_file_message and action is not SignalRAction.sync:
            # An import changes counts without sending a library message. Refetching the one entry is a
            # few KB; marking the whole library stale would cost megabytes per item.
            effective_action = await self._apply_file(action=action, resource=resource)

        await self._dispatch(name=name, action=effective_action, resource=resource)

        # The queue and health hubs only ever say "something changed" via a `sync`; the diff turns that
        # into the per-item `created` messages the raw stream withholds.
        if name is SignalRMessage.queue and action is SignalRAction.sync:
            await self._diff_queue()
        elif name is SignalRMessage.health and action is SignalRAction.sync:
            await self._diff_health()

    async def _dispatch(self, name: SignalRMessage, action: SignalRAction, resource: dict[str, Any]) -> None:
        """Fan one message out to every subscriber, swallowing whatever a callback raises.

        The callback belongs to the consumer, so a bug in it must not take down a listener the consumer
        is relying on staying up.
        """
        for callback in list(self._event_callbacks):
            try:
                await callback(name, action, resource)
            except asyncio.CancelledError:
                raise
            except Exception:
                LOGGER.exception("<%s.%s> | Subscriber raised | Name: %s", type(self).__name__, "_dispatch", name)

    def _library_file_count(self, series: Optional[Series]) -> int:
        """Returns the parent's file count, the number that rises on a first import but not on an upgrade."""
        return series.episode_file_count if series is not None else 0

    async def _apply_file(self, action: SignalRAction, resource: dict[str, Any]) -> SignalRAction:
        """Refresh the parent for a file message and label it an import or an upgrade for the subscribers."""
        parent_id: Optional[int] = resource.get(self._hub_file_id_key)
        before: int = self._library_file_count(self._series_cache.get(parent_id or 0))
        await self._refresh_series(series_id=parent_id)
        after: int = self._library_file_count(self._series_cache.get(parent_id or 0))
        # The hub sends `updated` for both a first import and a quality upgrade; only an import moves the
        # parent's file count, so a count that held steady is an upgrade.
        if action is SignalRAction.updated and after > before:
            return SignalRAction.created
        return action

    async def _diff_queue(self) -> None:
        """Re-read the queue and re-emit every record new since the last read as a `queue` `created`."""
        try:
            records: list[QueueRecord] = await self.queue()
        except SonarrError:
            LOGGER.debug("<%s.%s> | Queue read failed; grab diff skipped", type(self).__name__, "_diff_queue")
            return

        current_ids: set[int] = {record.id for record in records}
        # The first read after a connect is the baseline, not a burst of grabs for everything queued.
        if self._queue_seeded is False:
            self._queue_ids = current_ids
            self._queue_seeded = True
            return

        new_ids: set[int] = current_ids - self._queue_ids
        self._queue_ids = current_ids
        for record in records:
            if record.id in new_ids:
                await self._dispatch(name=SignalRMessage.queue, action=SignalRAction.created, resource=dict(record.to_json()))

    async def _diff_health(self) -> None:
        """Re-read the health warnings and re-emit every one new since the last read as a `health` `created`."""
        try:
            warnings: list[Health] = await self.health()
        except SonarrError:
            LOGGER.debug("<%s.%s> | Health read failed; warning diff skipped", type(self).__name__, "_diff_health")
            return

        # Health rows carry no id, so a warning is keyed on its source and message; the first read after
        # a connect is the baseline.
        current: dict[str, Health] = {f"{warning.source}::{warning.message}": warning for warning in warnings}
        if self._health_seeded is False:
            self._health_keys = set(current)
            self._health_seeded = True
            return

        new_keys: set[str] = set(current) - self._health_keys
        self._health_keys = set(current)
        for key in new_keys:
            await self._dispatch(name=SignalRMessage.health, action=SignalRAction.created, resource=dict(current[key].to_json()))

    def _apply_series(self, action: SignalRAction, resource: dict[str, Any]) -> None:
        """Update the library cache from a `series` hub message."""
        if action is SignalRAction.sync or not resource:
            # A bulk edit arrives as one `sync` with no body; the next read refetches.
            self._series_fetched = 0.0
            return

        series_id: int = resource.get("id", 0)
        if action is SignalRAction.deleted:
            self._series_cache.pop(series_id, None)
            LOGGER.debug("<%s.%s> | Cache drop | Id: %s", type(self).__name__, "_apply_series", series_id)
            return

        series: Series = Series(data=resource)  # type: ignore[arg-type] # the hub sends a whole SeriesPayload
        self._series_cache[series.id] = series
        LOGGER.debug("<%s.%s> | Cache update | Title: %s | Action: %s", type(self).__name__, "_apply_series", series.title, action)

    async def _refresh_series(self, series_id: Optional[int]) -> None:
        """Re-read one series into the cache, or mark the library stale when the id is unknown."""
        if not series_id:
            self._series_fetched = 0.0
            return
        try:
            await self.get_series(series_id=series_id, force=True)
        except SonarrError:
            # The series may have been deleted between the event and this read; the next full refresh
            # settles it either way, and a listener callback is no place to raise.
            LOGGER.debug("<%s.%s> | Refresh failed | Id: %s", type(self).__name__, "_refresh_series", series_id)


class RadarrAPI(SonarrAPI):
    """An async client for the Radarr v3 API, inheriting the shared *arr scaffolding from :class:`SonarrAPI`.

    Radarr manages movies where Sonarr manages series; the API shape and the SignalR hub protocol are
    identical, so everything below the resource name is reused. The library cache, the hub listener,
    quality profiles, root folders, system status and commands all work through inheritance.

    Use :meth:`library`, :meth:`lookup`, :meth:`find` and :meth:`get_series` as normal - they hit
    `/movie` instead of `/series` because of the class-level `_library_resource` override.
    Use :meth:`add_movie`, :meth:`search_movie` and :meth:`refresh_movie` instead of their
    `_series` counterparts, which carry the wrong body shape and command names for Radarr.
    :meth:`episodes` and :meth:`get_episode` have no movie equivalent and raise
    :class:`NotImplementedError` on this class.
    :meth:`missing` returns movies, and :meth:`releases` searches for a movie.

    .. note::
        Call :meth:`connect` before use and :meth:`close` on teardown, or use the class as an async
        context manager, which does both.

    Attributes
    ----------
    base_url : :class:`str`
        The instance root, without a trailing slash.
    listener : :class:`Optional[RadarrSignalR]`
        The hub listener, once :meth:`listen` has been called.

    """

    _default_port: ClassVar[int] = DEFAULT_RADARR_PORT
    _library_resource: ClassVar[str] = "movie"
    _queue_include_param: ClassVar[str] = "includeMovie"
    _queue_unknown_param: ClassVar[str] = "includeUnknownMovieItems"
    _delete_exclusion_param: ClassVar[str] = "addImportExclusion"
    _history_include_params: ClassVar[tuple[str, ...]] = ("includeMovie",)
    _history_id_param: ClassVar[str] = "movieIds"
    # Each number read off a live Radarr 5.14.
    _history_events: ClassVar[dict[HistoryEvent, int]] = {
        HistoryEvent.grabbed: 1,
        HistoryEvent.download_folder_imported: 3,
        HistoryEvent.download_failed: 4,
        HistoryEvent.movie_file_deleted: 6,
        HistoryEvent.movie_file_renamed: 8,
    }
    _hub_library_message: ClassVar[SignalRMessage] = SignalRMessage.movie
    _hub_file_message: ClassVar[SignalRMessage] = SignalRMessage.movie_file
    _hub_file_id_key: ClassVar[str] = "movieId"
    _signalr_class: ClassVar[type[SignalRClient]] = RadarrSignalR

    def check_version(self, status: Optional[SystemStatus] = None) -> tuple[bool, list[Advisory]]:
        """Radarr has its own versioning; the Sonarr advisory table does not apply.

        The status is still cached for :attr:`_status` access, but no advisories are checked.
        """
        if status is not None:
            self._status = status
        return True, []

    def _library_file_count(self, series: Optional[Series]) -> int:
        """A Radarr movie has at most one file, reported as `has_file` rather than an episode count."""
        return 1 if series is not None and series.has_file is True else 0

    async def episodes(self, series_id: int, *, include_episode_file: bool = True) -> list[Episode]:
        """Not available on Radarr; a movie has no episodes.

        Overridden so the call fails here rather than reaching `GET /episode`, which Radarr does not
        serve - the inherited method would spend a round trip only to raise `SonarrNotFoundError`.

        Raises
        ------
        NotImplementedError
            Always; Radarr manages movies, which have no episode concept.

        """
        msg = "Radarr manages movies, which have no episodes; `episodes` is Sonarr only."
        raise NotImplementedError(msg)

    async def get_episode(self, episode_id: int, *, include_episode_file: bool = True) -> Optional[Episode]:
        """Not available on Radarr; a movie has no episodes. See :meth:`episodes`.

        Raises
        ------
        NotImplementedError
            Always; Radarr manages movies, which have no episode concept.

        """
        msg = "Radarr manages movies, which have no episodes; `get_episode` is Sonarr only."
        raise NotImplementedError(msg)

    async def missing(self, *, monitored: bool = True, page_size: int = 250) -> list[Series]:
        """Return the movies that have no file.

        Reads `GET /wanted/missing` a page at a time until Radarr has no more to give.

        .. note::
            A movie that is not out yet is in the list too. :attr:`Series.is_available` says whether
            Radarr searches for the movie yet.

        Parameters
        ----------
        monitored : :class:`bool`, optional
            If `True`, only monitored movies are returned, by default True.
            - `False` returns the unmonitored movies in their place, Radarr never returns both.
        page_size : :class:`int`, optional
            How many movies to ask for per request, by default 250.

        Returns
        -------
        :class:`list[Series]`
            The missing movies, in the order Radarr lists them.

        """
        params: dict[str, Any] = {"page": 1, "pageSize": page_size, "monitored": str(monitored).lower()}
        parsed: list[Series] = []
        total: int = 1
        while len(parsed) < total:
            payload: MissingMoviePage = await self._request("GET", "wanted/missing", params=params)
            records: list[SeriesPayload] = payload.get("records", [])
            # An empty page means the list shrank while we were reading it.
            if not records:
                break

            parsed.extend([Series(data=entry) for entry in records])
            total = payload.get("totalRecords", 0)
            params["page"] += 1

        LOGGER.debug("<%s.%s> | Missing movies read | Count: %s", type(self).__name__, "missing", len(parsed))
        return parsed

    async def releases(
        self,
        *,
        movie_id: int,
        timeout: float = RELEASE_TIMEOUT,  # noqa: ASYNC109 # aiohttp needs the number, `asyncio.timeout()` can't raise its limit.
    ) -> list[Release]:
        """Return what the indexers have for a movie, with Radarr's verdict on each release.

        This is the search behind the Interactive Search button. Nothing is grabbed.
        :attr:`Release.rejections` holds the reasons Radarr would not grab a release by itself.

        .. warning::
            One call can take a minute or more, because Radarr waits on each indexer before it answers.

        Parameters
        ----------
        movie_id : :class:`int`
            The Radarr ID of the movie to search for, :attr:`Series.id`.
        timeout : :class:`float`, optional
            The timeout in seconds for the search, by default :data:`RELEASE_TIMEOUT`.

        Returns
        -------
        :class:`list[Release]`
            The releases, in the order Radarr ranks them.

        Raises
        ------
        SonarrConnectionError
            If the search ran longer than `timeout`.

        """
        payload: list[ReleasePayload] = await self._request("GET", "release", params={"movieId": movie_id}, timeout=timeout)
        return [Release(data=entry) for entry in payload]

    async def manual_import(self, download_id: str, *, filter_existing: bool = False) -> list[ManualImportItem]:
        """Not available on Radarr yet, because a file there is matched to a movie.

        Raises
        ------
        NotImplementedError
            Always. Radarr's `manualimport` answers with a movie, which this wrapper does not read yet.

        """
        msg = "`manual_import` is Sonarr only. Radarr's manual import is not read by this wrapper yet."
        raise NotImplementedError(msg)

    async def import_files(self, items: list[ManualImportItem], *, import_mode: Literal["auto", "move", "copy"] = "auto") -> Command:
        """Not available on Radarr yet, because a file there is imported as a movie.

        Raises
        ------
        NotImplementedError
            Always. Radarr's `ManualImport` command takes a movie ID, which this wrapper does not send yet.

        """
        msg = "`import_files` is Sonarr only. Radarr's manual import is not sent by this wrapper yet."
        raise NotImplementedError(msg)

    async def parse(self, title: str) -> ParseResult:
        """Not available on Radarr yet, because a movie title does not parse into episodes.

        Raises
        ------
        NotImplementedError
            Always. Radarr's `parse` answers with a movie, which this wrapper does not read yet.

        """
        msg = "`parse` is Sonarr only. Radarr's title parser is not read by this wrapper yet."
        raise NotImplementedError(msg)

    async def release_profiles(self) -> list[ReleaseProfile]:
        """Not available on Radarr, release profiles are a Sonarr setting.

        Raises
        ------
        NotImplementedError
            Always. This wrapper reads release profiles from Sonarr only.

        """
        msg = "`release_profiles` is Sonarr only."
        raise NotImplementedError(msg)

    async def add_movie(
        self,
        movie: Series,
        *,
        quality_profile_id: int,
        root_folder_path: str,
        monitored: bool = True,
        minimum_availability: str = "released",
        search_for_movie: bool = True,
        tags: Optional[list[int]] = None,
    ) -> Series:
        """Add a movie from a lookup result.

        Sends the lookup payload back with the local settings written over it, matching the pattern
        Radarr's own UI follows.

        Parameters
        ----------
        movie : :class:`Series`
            A result from :meth:`lookup`.
        quality_profile_id : :class:`int`
            From :meth:`quality_profiles`.
        root_folder_path : :class:`str`
            From :meth:`root_folders`.
        monitored : :class:`bool`, optional
            Whether the movie should be monitored on add, by default True.
        minimum_availability : :class:`str`, optional
            When Radarr considers the movie available, by default ``"released"``.
            One of ``announced``, ``inCinemas``, ``released``.
        search_for_movie : :class:`bool`, optional
            Start searching as soon as it is added, by default True.
        tags : :class:`Optional[list[int]]`, optional
            Tag ids to apply, by default `None`.

        Returns
        -------
        :class:`Series`
            The created movie, now with a real id.

        Raises
        ------
        SonarrValidationError
            Radarr refused it - most often because it is already in the library.

        """
        body: dict[str, Any] = dict(movie.to_json())
        body.update(
            {
                "qualityProfileId": quality_profile_id,
                "rootFolderPath": root_folder_path,
                "monitored": monitored,
                "minimumAvailability": minimum_availability,
                "tags": tags if tags is not None else [],
                "addOptions": {
                    "searchForMovie": search_for_movie,
                },
            }
        )
        # A lookup result carries `id: 0`; leaving it in makes Radarr read the POST as an edit of a
        # row that does not exist.
        body.pop("id", None)

        payload: SeriesPayload = await self._request("POST", self._library_resource, json_body=body)
        added: Series = Series(data=payload)
        self._series_cache[added.id] = added
        LOGGER.info("<%s.%s> | Added | Title: %s | Id: %s", __class__.__name__, "add_movie", added.title, added.id)
        return added

    async def search_movie(self, movie_id: int) -> Command:
        """Ask Radarr to search for a movie."""
        return await self.send_command(CommandName.movies_search, movieIds=[movie_id])

    async def refresh_movie(self, movie_id: int) -> Command:
        """Ask Radarr to refresh a movie's metadata and rescan its folder."""
        return await self.send_command(CommandName.refresh_movie, movieId=movie_id)
