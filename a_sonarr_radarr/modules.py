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

import datetime
import logging
from typing import TYPE_CHECKING, Any, ClassVar, Optional, Union

from ._enums import CoverType, HistoryEvent, SeriesStatus, SeriesType

if TYPE_CHECKING:
    from ._types import (
        CommandPayload,
        CustomFormatPayload,
        DiskSpacePayload,
        DownloadClientPayload,
        EpisodeFilePayload,
        EpisodePayload,
        HealthPayload,
        HistoryRecordPayload,
        ImagePayload,
        IndexerPayload,
        LanguagePayload,
        LogRecordPayload,
        ManualImportFile,
        ManualImportPayload,
        MediaManagementPayload,
        ParsedEpisodeInfo,
        ParsePayload,
        ProviderField,
        QualityDefinitionPayload,
        QualityModel,
        QualityProfilePayload,
        QueueRecordPayload,
        ReleasePayload,
        ReleaseProfilePayload,
        RootFolderPayload,
        SeasonPayload,
        SeriesPayload,
        SystemStatusPayload,
    )

    # What a settings row can hold in its `value`.
    FieldValueAlias = Union[str, int, bool, list[int]]

    PayloadAlias = Union[
        SeriesPayload,
        SeasonPayload,
        EpisodePayload,
        EpisodeFilePayload,
        QualityProfilePayload,
        RootFolderPayload,
        QueueRecordPayload,
        ReleasePayload,
        IndexerPayload,
        DownloadClientPayload,
        ReleaseProfilePayload,
        CustomFormatPayload,
        QualityDefinitionPayload,
        ParsePayload,
        ManualImportPayload,
        HistoryRecordPayload,
        MediaManagementPayload,
        LogRecordPayload,
        SystemStatusPayload,
        HealthPayload,
        DiskSpacePayload,
        CommandPayload,
    ]

__all__ = (
    "Command",
    "CustomFormat",
    "DiskSpace",
    "DownloadClient",
    "Episode",
    "EpisodeFile",
    "Generic",
    "Health",
    "HistoryRecord",
    "Indexer",
    "LogRecord",
    "ManualImportItem",
    "MediaManagement",
    "ParseResult",
    "QualityDefinition",
    "QualityProfile",
    "QueueRecord",
    "Release",
    "ReleaseProfile",
    "RootFolder",
    "Season",
    "Series",
    "SystemStatus",
    "to_datetime",
    "to_settings",
    "to_size",
)

LOGGER = logging.getLogger(__name__)

# Sonarr reports every size in bytes, including a 130GB series, so a plain int is unreadable anywhere
# it is shown to a person.
_SIZE_UNITS: tuple[str, ...] = ("B", "KB", "MB", "GB", "TB", "PB")


def to_datetime(value: Optional[str]) -> Optional[datetime.datetime]:
    """Parse one of Sonarr's ISO 8601 timestamps into an aware :class:`datetime.datetime`.

    Sonarr sends UTC with a `Z` suffix, and sends the key with a `null` for "never" - an ended series
    has no `nextAiring` - so a missing value is a normal answer rather than an error.

    Parameters
    ----------
    value : :class:`Optional[str]`
        The timestamp as Sonarr sent it.

    Returns
    -------
    :class:`Optional[datetime.datetime]`
        An aware datetime, or `None` when the value was absent or unparseable.

    """
    if not value:
        return None
    try:
        parsed: datetime.datetime = datetime.datetime.fromisoformat(value)
    except ValueError:
        LOGGER.debug("<%s> | Unparseable timestamp | Value: %s", "to_datetime", value)
        return None
    # A naive value means Sonarr omitted the offset; it is still UTC, so say so rather than letting it
    # compare against an aware `now()` and raise.
    return parsed.replace(tzinfo=datetime.UTC) if parsed.tzinfo is None else parsed


def to_size(value: Optional[Union[int, float]], *, precision: int = 1) -> str:
    """Render a byte count as a human readable size.

    Parameters
    ----------
    value : :class:`Optional[Union[int, float]]`
        The size in bytes.
    precision : :class:`int`, optional
        Decimal places on everything above bytes, by default 1.

    Returns
    -------
    :class:`str`
        The size with its unit, or `0 B` when there was nothing to render.

    """
    if not value or value < 0:
        return "0 B"
    size: float = float(value)
    for unit in _SIZE_UNITS:
        if size < 1024 or unit == _SIZE_UNITS[-1]:
            return f"{size:,.0f} {unit}" if unit == "B" else f"{size:,.{precision}f} {unit}"
        size /= 1024
    return f"{size:,.{precision}f} {_SIZE_UNITS[-1]}"


class Generic:
    """Base for everything this wrapper hands back.

    Keeps the payload it was built from on `_raw`, so an add can take a lookup result straight back to
    Sonarr without this layer having to round-trip every field it does not model.
    """

    _repr_keys: ClassVar[tuple[str, ...]] = ()

    def __init__(self, data: PayloadAlias) -> None:
        self._raw: PayloadAlias = data

    def __str__(self) -> str:
        return self.__repr__()

    def __repr__(self) -> str:
        keys: tuple[str, ...] = self._repr_keys or tuple(sorted(self._raw))
        body: str = "\n".join(f"{key}: {getattr(self, key, self._raw.get(key))}" for key in keys)
        return f"\n\n__{self.__class__.__name__}__\n{body}\n"

    def to_json(self) -> PayloadAlias:
        """Return the payload exactly as Sonarr sent it."""
        return self._raw


class Season(Generic):
    """One season of a series, with the per-season counts Sonarr keeps."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("season_number", "monitored", "episode_file_count", "total_episode_count")

    def __init__(self, data: SeasonPayload) -> None:
        super().__init__(data)
        self.season_number: int = data.get("seasonNumber", 0)
        self.monitored: bool = data.get("monitored", False)
        statistics: dict[str, Any] = dict(data.get("statistics", {}))
        self.episode_file_count: int = statistics.get("episodeFileCount", 0)
        self.episode_count: int = statistics.get("episodeCount", 0)
        self.total_episode_count: int = statistics.get("totalEpisodeCount", 0)
        self.size_on_disk: int = statistics.get("sizeOnDisk", 0)
        self.percent_of_episodes: float = statistics.get("percentOfEpisodes", 0.0)

    @property
    def specials(self) -> bool:
        """Whether this is the specials season, which Sonarr numbers zero."""
        return self.season_number == 0

    @property
    def label(self) -> str:
        """Returns the season's display name, `Specials` included."""
        return "Specials" if self.specials else f"Season {self.season_number}"

    @property
    def size_display(self) -> str:
        """Returns `size_on_disk` humanised."""
        return to_size(self.size_on_disk)


class Series(Generic):
    """A show, whether it is in the library or only a lookup result.

    .. note::
        `series/lookup` returns the same shape with `id` at zero and the local-only keys missing, so
        one class covers both; :attr:`in_library` is the field that tells them apart.

    """

    _repr_keys: ClassVar[tuple[str, ...]] = ("id", "title", "year", "tvdb_id", "status", "monitored")

    def __init__(self, data: SeriesPayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.title: str = data.get("title", "Unknown")
        self.sort_title: str = data.get("sortTitle", self.title.casefold())
        self.title_slug: str = data.get("titleSlug", "")
        self.tvdb_id: int = data.get("tvdbId", 0)
        self.tmdb_id: int = data.get("tmdbId", 0)
        self.imdb_id: Optional[str] = data.get("imdbId")
        self.overview: Optional[str] = data.get("overview")
        self.network: Optional[str] = data.get("network")
        self.year: int = data.get("year", 0)
        self.runtime: int = data.get("runtime", 0)
        self.certification: Optional[str] = data.get("certification")
        self.genres: list[str] = list(data.get("genres", []))
        self.tags: list[int] = list(data.get("tags", []))
        self.monitored: bool = data.get("monitored", False)
        self.season_folder: bool = data.get("seasonFolder", True)
        # Radarr reports a movie's single file as a bool; Sonarr has none and counts episode files instead.
        self.has_file: bool = data.get("hasFile", False)
        # Radarr only. A movie is searched for once it reaches its `minimum_availability`.
        self.minimum_availability: Optional[str] = data.get("minimumAvailability")
        self.is_available: bool = data.get("isAvailable", False)
        self.path: Optional[str] = data.get("path")
        self.quality_profile_id: int = data.get("qualityProfileId", 0)
        self.images: list[ImagePayload] = list(data.get("images", []))
        self.seasons: list[Season] = [Season(data=season) for season in data.get("seasons", [])]

        # `status` and `seriesType` are open strings on the wire; a value the enum has not met yet is
        # a Sonarr upgrade, not a bug, so keep the raw string rather than raising on it.
        self.status: Union[SeriesStatus, str] = self._coerce(SeriesStatus, data.get("status"))
        self.series_type: Union[SeriesType, str] = self._coerce(SeriesType, data.get("seriesType"))

        statistics: dict[str, Any] = dict(data.get("statistics", {}))
        self.season_count: int = statistics.get("seasonCount", len([season for season in self.seasons if not season.specials]))
        self.episode_file_count: int = statistics.get("episodeFileCount", 0)
        self.episode_count: int = statistics.get("episodeCount", 0)
        self.total_episode_count: int = statistics.get("totalEpisodeCount", 0)
        self.size_on_disk: int = statistics.get("sizeOnDisk", 0)
        self.percent_of_episodes: float = statistics.get("percentOfEpisodes", 0.0)

        ratings: dict[str, Any] = dict(data.get("ratings", {}))
        self.rating: Optional[float] = ratings.get("value")
        self.rating_votes: int = ratings.get("votes", 0)

        self.next_airing: Optional[datetime.datetime] = to_datetime(data.get("nextAiring"))
        self.previous_airing: Optional[datetime.datetime] = to_datetime(data.get("previousAiring"))
        self.first_aired: Optional[datetime.datetime] = to_datetime(data.get("firstAired"))
        self.last_aired: Optional[datetime.datetime] = to_datetime(data.get("lastAired"))
        self.added: Optional[datetime.datetime] = to_datetime(data.get("added"))

    @staticmethod
    def _coerce[EnumT: (SeriesStatus, SeriesType)](enum: type[EnumT], value: Optional[str]) -> Union[EnumT, str]:
        """Returns the enum member for a wire value, or the value itself when Sonarr has invented a new one."""
        if value is None:
            return ""
        try:
            return enum(value)
        except ValueError:
            LOGGER.debug("<%s._coerce> | Unknown %s | Value: %s", __class__.__name__, enum.__name__, value)
            return value

    def __hash__(self) -> int:
        return hash(self.tvdb_id)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, self.__class__) and self.tvdb_id == other.tvdb_id

    @property
    def in_library(self) -> bool:
        """Whether Sonarr already has this series.

        A `series/lookup` result carries `id: 0` until it is added, which is the only reliable way to
        tell a search hit from a library entry - the rest of the payload is identical.
        """
        return self.id > 0

    @property
    def display_title(self) -> str:
        """Returns `Title (Year)`, or just the title when the year is unknown."""
        return f"{self.title} ({self.year})" if self.year else self.title

    @property
    def size_display(self) -> str:
        """Returns `size_on_disk` humanised."""
        return to_size(self.size_on_disk)

    @property
    def missing_episode_count(self) -> int:
        """Returns how many monitored episodes have aired without a file landing."""
        return max(0, self.episode_count - self.episode_file_count)

    @property
    def complete(self) -> bool:
        """Whether every episode Sonarr is tracking has a file."""
        return self.episode_count > 0 and self.episode_file_count >= self.episode_count

    @property
    def continuing(self) -> bool:
        """Whether the show is still producing episodes."""
        return self.status == SeriesStatus.continuing

    def image(self, cover_type: CoverType = CoverType.poster) -> Optional[str]:
        """Returns the remote URL for one of the series' images.

        Only `remoteUrl` is any use outside Sonarr - the sibling `url` is a path on the Sonarr host and
        needs the API key, which cannot be attached to an image Discord fetches itself.

        Parameters
        ----------
        cover_type : :class:`CoverType`, optional
            Which artwork to look for, by default :attr:`CoverType.poster`.

        Returns
        -------
        :class:`Optional[str]`
            The remote URL, or `None` when TVDB has no art of that kind.

        """
        for entry in self.images:
            if entry.get("coverType") == cover_type.value:
                remote: Optional[str] = entry.get("remoteUrl")
                if remote:
                    return remote
        return None

    @property
    def poster(self) -> Optional[str]:
        """Returns the poster art, the portrait image used as a thumbnail."""
        return self.image(CoverType.poster)

    @property
    def fanart(self) -> Optional[str]:
        """Returns the fanart, the wide backdrop used as a banner."""
        return self.image(CoverType.fanart)

    @property
    def banner(self) -> Optional[str]:
        """Returns the banner art; a wider, shorter crop than :attr:`fanart`."""
        return self.image(CoverType.banner)

    @property
    def imdb_url(self) -> Optional[str]:
        """Returns the IMDb page for the series, when Sonarr knows its IMDb id."""
        return f"https://www.imdb.com/title/{self.imdb_id}/" if self.imdb_id else None

    @property
    def tvdb_url(self) -> Optional[str]:
        """Returns the TVDB page for the series."""
        return f"https://www.thetvdb.com/dereferrer/series/{self.tvdb_id}" if self.tvdb_id else None

    def web_url(self, base_url: str) -> Optional[str]:
        """Returns the series' page in the Sonarr web UI.

        Parameters
        ----------
        base_url : :class:`str`
            The instance root, without a trailing slash.

        Returns
        -------
        :class:`Optional[str]`
            The deep link, or `None` when the payload had no slug to build one from.

        """
        return f"{base_url.rstrip('/')}/series/{self.title_slug}" if self.title_slug else None


class EpisodeFile(Generic):
    """One file on disk backing an episode; the resource an `episodefile` hub message carries.

    An import arrives over the hub as one of these, so parsing it is what turns the raw event into the
    season, quality and size a notification wants to show. The nested `mediaInfo` and language details
    are left on `_raw` for a caller that needs them.
    """

    _repr_keys: ClassVar[tuple[str, ...]] = ("id", "season_number", "quality", "size")

    def __init__(self, data: EpisodeFilePayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.series_id: int = data.get("seriesId", 0)
        self.season_number: int = data.get("seasonNumber", 0)
        self.relative_path: Optional[str] = data.get("relativePath")
        self.path: Optional[str] = data.get("path")
        self.size: int = data.get("size", 0)
        self.release_group: Optional[str] = data.get("releaseGroup")
        self.date_added: Optional[datetime.datetime] = to_datetime(data.get("dateAdded"))

        # `quality` wraps the resolved quality one level further down under its own `quality` key; the
        # name is the only part shown to a person, so the revision and mediaInfo beside it are skipped.
        quality: dict[str, Any] = dict(data.get("quality", {}))
        self.quality: str = dict(quality.get("quality", {})).get("name", "Unknown")

    @property
    def size_display(self) -> str:
        """Returns `size` humanised."""
        return to_size(self.size)


class Episode(Generic):
    """One episode of a series.

    .. note::
        Sonarr only. Radarr manages movies, which have no episodes, so :class:`RadarrAPI` never
        returns one of these.

    """

    _repr_keys: ClassVar[tuple[str, ...]] = ("id", "code", "title", "has_file")

    def __init__(self, data: EpisodePayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.series_id: int = data.get("seriesId", 0)
        self.tvdb_id: int = data.get("tvdbId", 0)
        self.episode_file_id: int = data.get("episodeFileId", 0)
        self.season_number: int = data.get("seasonNumber", 0)
        self.episode_number: int = data.get("episodeNumber", 0)
        self.absolute_episode_number: Optional[int] = data.get("absoluteEpisodeNumber")
        self.title: str = data.get("title", "TBA")
        self.overview: Optional[str] = data.get("overview")
        self.has_file: bool = data.get("hasFile", False)
        self.monitored: bool = data.get("monitored", False)
        self.runtime: int = data.get("runtime", 0)
        self.air_date: Optional[datetime.datetime] = to_datetime(data.get("airDateUtc"))

        # `episodeFile` is present only when the episode was fetched with `includeEpisodeFile`; an
        # unaired or unimported episode has no file at all, so a missing key is the normal answer.
        file_data: Optional[EpisodeFilePayload] = data.get("episodeFile")
        self.file: Optional[EpisodeFile] = EpisodeFile(data=file_data) if file_data is not None else None

        # Only `/wanted/missing` embeds the series, and only when it was asked to.
        series_data: Optional[SeriesPayload] = data.get("series")
        self.series: Optional[Series] = Series(data=series_data) if series_data is not None else None

    @property
    def code(self) -> str:
        """Returns the `S01E05` style code Sonarr numbers the episode by; a special is season zero."""
        return f"S{self.season_number:02d}E{self.episode_number:02d}"

    @property
    def specials(self) -> bool:
        """Whether this is a special, which Sonarr files under season zero."""
        return self.season_number == 0

    @property
    def display_title(self) -> str:
        """Returns `S01E05 - Title`, the one-line label for a notification."""
        return f"{self.code} - {self.title}"

    @property
    def aired(self) -> bool:
        """Whether the episode's air date has passed; `False` when Sonarr has no date for it yet."""
        return self.air_date is not None and self.air_date <= datetime.datetime.now(tz=datetime.UTC)


class QualityProfile(Generic):
    """A named quality target; the `qualityProfileId` an add has to pick."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("id", "name")

    def __init__(self, data: QualityProfilePayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.name: str = data.get("name", "Unknown")
        self.upgrade_allowed: bool = data.get("upgradeAllowed", False)


class RootFolder(Generic):
    """A library path Sonarr will write into."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("id", "path", "accessible", "free_space")

    def __init__(self, data: RootFolderPayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.path: str = data.get("path", "")
        self.accessible: bool = data.get("accessible", True)
        self.free_space: int = data.get("freeSpace", 0)

    @property
    def free_space_display(self) -> str:
        """Returns `free_space` humanised."""
        return to_size(self.free_space)


class QueueRecord(Generic):
    """One item Sonarr is currently downloading, importing or stuck on."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("id", "title", "status", "progress")

    def __init__(self, data: QueueRecordPayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.series_id: int = data.get("seriesId", 0)
        self.episode_id: int = data.get("episodeId", 0)
        self.season_number: int = data.get("seasonNumber", 0)
        self.title: str = data.get("title", "Unknown")
        self.status: str = data.get("status", "unknown")
        self.size: float = data.get("size", 0.0)
        self.size_left: float = data.get("sizeleft", 0.0)
        self.time_left: Optional[str] = data.get("timeleft")
        self.download_client: Optional[str] = data.get("downloadClient")
        self.indexer: Optional[str] = data.get("indexer")
        self.protocol: Optional[str] = data.get("protocol")
        self.error_message: Optional[str] = data.get("errorMessage")
        self.tracked_download_state: Optional[str] = data.get("trackedDownloadState")
        self.tracked_download_status: Optional[str] = data.get("trackedDownloadStatus")
        self.estimated_completion_time: Optional[datetime.datetime] = to_datetime(data.get("estimatedCompletionTime"))
        self.added: Optional[datetime.datetime] = to_datetime(data.get("added"))
        self.output_path: Optional[str] = data.get("outputPath")
        self.episode_has_file: bool = data.get("episodeHasFile", False)

        # A season pack is a single download with a queue record per episode, they share this ID.
        self.download_id: Optional[str] = data.get("downloadId")

        # Why Sonarr is holding the record, as the web panel lists it under the warning icon.
        self.status_messages: list[str] = []
        for entry in data.get("statusMessages", []):
            self.status_messages.extend(entry.get("messages", []))

    @property
    def progress(self) -> float:
        """Returns how much of the release has landed, as a percentage.

        Sonarr sends `size` and `sizeleft` rather than a percentage, and sends both as zero for an item
        that is queued but not started.
        """
        if self.size <= 0:
            return 0.0
        return max(0.0, min(100.0, ((self.size - self.size_left) / self.size) * 100))

    @property
    def size_display(self) -> str:
        """Returns the total release size, humanised."""
        return to_size(self.size)

    @property
    def stalled(self) -> bool:
        """Whether this item needs a person to look at it rather than time to pass."""
        return bool(self.error_message) or self.tracked_download_status in {"warning", "error"}


class Release(Generic):
    """One search result from an indexer, with the verdict Sonarr or Radarr reached on it.

    .. note::
        A Radarr release fills `movie_titles`, `mapped_movie_id` and `edition`, and leaves the series
        and episode attributes empty.

    """

    _repr_keys: ClassVar[tuple[str, ...]] = ("title", "indexer", "quality", "approved", "rejections")

    def __init__(self, data: ReleasePayload) -> None:
        super().__init__(data)
        self.guid: str = data.get("guid", "")
        self.title: str = data.get("title", "Unknown")
        self.series_title: Optional[str] = data.get("seriesTitle")
        self.indexer_id: int = data.get("indexerId", 0)
        self.indexer: Optional[str] = data.get("indexer")
        self.protocol: Optional[str] = data.get("protocol")
        self.size: int = data.get("size", 0)
        self.age: int = data.get("age", 0)
        self.seeders: Optional[int] = data.get("seeders")
        self.leechers: Optional[int] = data.get("leechers")
        self.release_group: Optional[str] = data.get("releaseGroup")
        self.info_url: Optional[str] = data.get("infoUrl")
        self.publish_date: Optional[datetime.datetime] = to_datetime(data.get("publishDate"))

        # What Sonarr parsed out of the title.
        # The `mapped_` values are the series and episodes Sonarr matched the title to.
        # They stay empty when Sonarr could not place the title.
        self.full_season: bool = data.get("fullSeason", False)
        self.season_number: int = data.get("seasonNumber", 0)
        self.episode_numbers: list[int] = list(data.get("episodeNumbers", []))
        self.absolute_episode_numbers: list[int] = list(data.get("absoluteEpisodeNumbers", []))
        self.mapped_series_id: Optional[int] = data.get("mappedSeriesId")
        self.mapped_season_number: Optional[int] = data.get("mappedSeasonNumber")
        self.mapped_episode_numbers: list[int] = list(data.get("mappedEpisodeNumbers") or [])
        self.absolute_numbering: bool = data.get("isAbsoluteNumbering", False)
        self.special: bool = data.get("special", False)

        # What Radarr parsed out of the title, and the movie it matched the title to.
        self.movie_titles: list[str] = list(data.get("movieTitles", []))
        self.mapped_movie_id: Optional[int] = data.get("mappedMovieId")
        self.edition: Optional[str] = data.get("edition")

        # `quality` nests the same way it does on an `EpisodeFile`.
        quality: dict[str, Any] = dict(data.get("quality", {}))
        self.quality: str = dict(quality.get("quality", {})).get("name", "Unknown")
        self.languages: list[str] = [entry.get("name", "Unknown") for entry in data.get("languages", [])]
        self.custom_formats: list[str] = [entry.get("name", "Unknown") for entry in data.get("customFormats", [])]
        self.custom_format_score: int = data.get("customFormatScore", 0)

        self.approved: bool = data.get("approved", False)
        self.rejected: bool = data.get("rejected", False)
        self.temporarily_rejected: bool = data.get("temporarilyRejected", False)
        self.download_allowed: bool = data.get("downloadAllowed", False)

        # Sonarr 4.0 sends each rejection as a plain string, newer builds send an object.
        self.rejections: list[str] = []
        for entry in data.get("rejections", []):
            if isinstance(entry, str):
                self.rejections.append(entry)
            else:
                self.rejections.append(entry.get("message") or entry.get("reason", "Unknown"))

    @property
    def size_display(self) -> str:
        """Returns `size` humanised."""
        return to_size(self.size)


def to_settings(fields: list[ProviderField]) -> dict[str, FieldValueAlias]:
    """Flatten the rows of a settings form into a `name` to `value` dict.

    A row marked as a secret is left out, an API key or a password has no place in a log line. The
    secret is still on the payload `to_json()` returns, which a `PUT` needs sent back.

    Parameters
    ----------
    fields : :class:`list[ProviderField]`
        The `fields` of an indexer or of a custom format condition.

    Returns
    -------
    :class:`dict[str, FieldValueAlias]`
        The settings that hold a value, keyed by the setting's name.

    """
    settings: dict[str, FieldValueAlias] = {}
    for field in fields:
        if field.get("privacy", "normal") != "normal" or "value" not in field:
            continue
        settings[field.get("name", "unknown")] = field["value"]
    return settings


class Indexer(Generic):
    """One indexer Sonarr searches, with the settings from the indexer's form."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("id", "name", "implementation", "protocol", "priority")

    def __init__(self, data: IndexerPayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.name: str = data.get("name", "Unknown")
        self.implementation: str = data.get("implementation", "Unknown")
        self.protocol: str = data.get("protocol", "unknown")
        self.priority: int = data.get("priority", 25)
        self.enable_rss: bool = data.get("enableRss", False)
        self.enable_automatic_search: bool = data.get("enableAutomaticSearch", False)
        self.enable_interactive_search: bool = data.get("enableInteractiveSearch", False)
        self.supports_rss: bool = data.get("supportsRss", False)
        self.supports_search: bool = data.get("supportsSearch", False)
        self.tags: list[int] = list(data.get("tags", []))

        # The form's rows, such as `baseUrl`, `categories` and `additionalParameters`.
        self.settings: dict[str, FieldValueAlias] = to_settings(fields=data.get("fields", []))


class DownloadClient(Generic):
    """One download client Sonarr sends a grabbed release to, with the settings from the client's form."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("id", "name", "implementation", "protocol", "enabled", "priority")

    def __init__(self, data: DownloadClientPayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.name: str = data.get("name", "Unknown")
        self.implementation: str = data.get("implementation", "Unknown")
        self.protocol: str = data.get("protocol", "unknown")
        self.enabled: bool = data.get("enable", False)
        self.priority: int = data.get("priority", 1)
        self.tags: list[int] = list(data.get("tags", []))

        # Whether Sonarr takes a finished download out of the client once the client reports it stopped.
        # For a torrent that is after the seed limits are met.
        self.remove_completed: bool = data.get("removeCompletedDownloads", False)
        self.remove_failed: bool = data.get("removeFailedDownloads", False)

        # The form's rows, such as `host`, `port` and `tvCategory`. A password is left out.
        self.settings: dict[str, FieldValueAlias] = to_settings(fields=data.get("fields", []))


class ReleaseProfile(Generic):
    """The terms a release title must or must not hold for Sonarr to accept the release."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("id", "name", "enabled", "required", "ignored", "indexer_id")

    def __init__(self, data: ReleaseProfilePayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.name: str = data.get("name", "Unknown")
        self.enabled: bool = data.get("enabled", False)
        self.required: list[str] = list(data.get("required", []))
        self.ignored: list[str] = list(data.get("ignored", []))
        self.tags: list[int] = list(data.get("tags", []))

        # 0 applies the profile to every indexer.
        self.indexer_id: int = data.get("indexerId", 0)


class CustomFormat(Generic):
    """A named set of conditions on a release, which a quality profile gives a score."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("id", "name", "conditions")

    def __init__(self, data: CustomFormatPayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.name: str = data.get("name", "Unknown")
        self.include_when_renaming: bool = data.get("includeCustomFormatWhenRenaming", False)

        # Each condition's name with the settings from the condition's form.
        # A title condition holds the regular expression under `value`.
        self.conditions: dict[str, dict[str, FieldValueAlias]] = {}
        for entry in data.get("specifications", []):
            self.conditions[entry.get("name", "Unknown")] = to_settings(fields=entry.get("fields", []))


class QualityDefinition(Generic):
    """The size limits Sonarr holds a release of one quality to, in megabytes per minute of runtime."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("id", "quality", "min_size", "preferred_size", "max_size")

    def __init__(self, data: QualityDefinitionPayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.title: str = data.get("title", "Unknown")
        self.weight: int = data.get("weight", 0)
        quality: dict[str, Any] = dict(data.get("quality", {}))
        self.quality: str = quality.get("name", "Unknown")
        self.min_size: float = data.get("minSize", 0.0)

        # `None` on a quality that has no upper limit.
        self.max_size: Optional[float] = data.get("maxSize")
        self.preferred_size: Optional[float] = data.get("preferredSize")


class ParseResult(Generic):
    """How Sonarr reads one release title, and what the title matched in the library.

    .. note::
        Sonarr only. :class:`RadarrAPI` never returns a parse result.

    """

    _repr_keys: ClassVar[tuple[str, ...]] = ("title", "parsed", "series", "quality", "custom_formats", "custom_format_score")

    def __init__(self, data: ParsePayload) -> None:
        super().__init__(data)
        self.title: str = data.get("title", "")

        # Sonarr sends no `parsedEpisodeInfo` for a title the parser can't read.
        info: Optional[ParsedEpisodeInfo] = data.get("parsedEpisodeInfo")
        self.parsed: bool = info is not None
        self.series_title: Optional[str] = None
        self.release_group: Optional[str] = None
        self.quality: str = "Unknown"
        self.season_number: int = 0
        self.episode_numbers: list[int] = []
        self.absolute_episode_numbers: list[int] = []
        self.full_season: bool = False
        self.special: bool = False
        if info is not None:
            self.series_title = info.get("seriesTitle")
            self.release_group = info.get("releaseGroup")
            # `quality` nests the same way it does on an `EpisodeFile`.
            quality: dict[str, Any] = dict(info.get("quality", {}))
            self.quality = dict(quality.get("quality", {})).get("name", "Unknown")
            self.season_number = info.get("seasonNumber", 0)
            self.episode_numbers = list(info.get("episodeNumbers", []))
            self.absolute_episode_numbers = list(info.get("absoluteEpisodeNumbers", []))
            self.full_season = info.get("fullSeason", False)
            self.special = info.get("special", False)

        # The series and episodes in the library the title matched, `None` and empty when it matched no series.
        series_data: Optional[SeriesPayload] = data.get("series")
        self.series: Optional[Series] = Series(data=series_data) if series_data is not None else None
        self.episodes: list[Episode] = [Episode(data=entry) for entry in data.get("episodes", [])]

        self.languages: list[str] = [entry.get("name", "Unknown") for entry in data.get("languages", [])]
        self.custom_formats: list[str] = [entry.get("name", "Unknown") for entry in data.get("customFormats", [])]

        # The score in the quality profile of the matched series.
        self.custom_format_score: int = data.get("customFormatScore", 0)


class ManualImportItem(Generic):
    """One file inside a finished download, with the series and episodes Sonarr matched the file to.

    .. note::
        Sonarr only. :class:`RadarrAPI` never returns a manual import item.

    """

    _repr_keys: ClassVar[tuple[str, ...]] = ("relative_path", "series", "episodes", "quality", "rejections")

    def __init__(self, data: ManualImportPayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.path: str = data.get("path", "")
        self.relative_path: str = data.get("relativePath", "")
        self.folder_name: Optional[str] = data.get("folderName")
        self.name: str = data.get("name", "")
        self.size: int = data.get("size", 0)
        self.download_id: Optional[str] = data.get("downloadId")
        self.release_group: Optional[str] = data.get("releaseGroup")
        self.release_type: str = data.get("releaseType", "unknown")

        # The series and episodes Sonarr matched the file to, `None` and empty for a file it could not match.
        series_data: Optional[SeriesPayload] = data.get("series")
        self.series: Optional[Series] = Series(data=series_data) if series_data is not None else None
        self.episodes: list[Episode] = [Episode(data=entry) for entry in data.get("episodes", [])]

        # `quality` nests the same way it does on an `EpisodeFile`.
        quality: dict[str, Any] = dict(data.get("quality", {}))
        self.quality: str = dict(quality.get("quality", {})).get("name", "Unknown")
        self.languages: list[str] = [entry.get("name", "Unknown") for entry in data.get("languages", [])]
        self.custom_formats: list[str] = [entry.get("name", "Unknown") for entry in data.get("customFormats", [])]
        self.custom_format_score: int = data.get("customFormatScore", 0)

        # Why the automatic import turned the file down. A manual import brings the file in anyway.
        self.rejections: list[str] = [entry.get("reason") or entry.get("message", "Unknown") for entry in data.get("rejections", [])]

        # Kept as Sonarr sent them, a `ManualImport` command takes them back unchanged.
        self._quality: Optional[QualityModel] = data.get("quality")
        self._languages: list[LanguagePayload] = list(data.get("languages", []))
        self._indexer_flags: int = data.get("indexerFlags", 0)

    @property
    def matched(self) -> bool:
        """Whether Sonarr matched the file to a series and to an episode or more."""
        return self.series is not None and len(self.episodes) > 0

    @property
    def size_display(self) -> str:
        """Returns `size` humanised."""
        return to_size(self.size)

    def to_import(self) -> ManualImportFile:
        """Returns the file as an entry of `files` in the body of a `ManualImport` command.

        Raises
        ------
        ValueError
            If Sonarr matched the file to no series or to no episode, or read no quality from it.

        """
        if self.series is None or not self.episodes or self._quality is None:
            msg = f"Sonarr matched `{self.relative_path}` to no series, episode or quality, there is nothing to import the file as."
            raise ValueError(msg)

        entry: ManualImportFile = {
            "path": self.path,
            "seriesId": self.series.id,
            "episodeIds": [episode.id for episode in self.episodes],
            "quality": self._quality,
            "languages": self._languages,
            "indexerFlags": self._indexer_flags,
            "releaseType": self.release_type,
        }
        if self.folder_name is not None:
            entry["folderName"] = self.folder_name
        if self.release_group is not None:
            entry["releaseGroup"] = self.release_group
        if self.download_id is not None:
            entry["downloadId"] = self.download_id
        return entry


class HistoryRecord(Generic):
    """One event from the history, a grab, an import, a failed download or a file change."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("date", "event_type", "source_title", "quality")

    def __init__(self, data: HistoryRecordPayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.episode_id: int = data.get("episodeId", 0)
        self.source_title: str = data.get("sourceTitle", "Unknown")
        self.date: Optional[datetime.datetime] = to_datetime(data.get("date"))
        self.download_id: Optional[str] = data.get("downloadId")
        self.quality_cutoff_not_met: bool = data.get("qualityCutoffNotMet", False)

        # The Sonarr ID of the series, or on Radarr the ID of the movie.
        self.series_id: int = data.get("seriesId", data.get("movieId", 0))

        # An event the enum has not met yet is kept as the raw string.
        self.event_type: Union[HistoryEvent, str] = data.get("eventType", "unknown")
        try:
            self.event_type = HistoryEvent(self.event_type)
        except ValueError:
            LOGGER.debug("<%s.__init__> | Unknown history event | Value: %s", __class__.__name__, self.event_type)

        # `quality` nests the same way it does on an `EpisodeFile`.
        quality: dict[str, Any] = dict(data.get("quality", {}))
        self.quality: str = dict(quality.get("quality", {})).get("name", "Unknown")
        self.languages: list[str] = [entry.get("name", "Unknown") for entry in data.get("languages", [])]
        self.custom_formats: list[str] = [entry.get("name", "Unknown") for entry in data.get("customFormats", [])]
        self.custom_format_score: int = data.get("customFormatScore", 0)

        # The details of the event. The keys change with the event, see the properties below.
        self.data: dict[str, Optional[str]] = dict(data.get("data", {}))

        # The series or the movie, and on Sonarr the episode, when the history was asked to embed them.
        series_data: Optional[SeriesPayload] = data.get("series", data.get("movie"))
        self.series: Optional[Series] = Series(data=series_data) if series_data is not None else None
        episode_data: Optional[EpisodePayload] = data.get("episode")
        self.episode: Optional[Episode] = Episode(data=episode_data) if episode_data is not None else None

    @property
    def indexer(self) -> Optional[str]:
        """Returns the indexer a grab came from, `None` on the other events."""
        return self.data.get("indexer")

    @property
    def download_client(self) -> Optional[str]:
        """Returns the name of the download client a grab, an import or a failure went through."""
        return self.data.get("downloadClientName") or self.data.get("downloadClient")

    @property
    def release_source(self) -> Optional[str]:
        """Returns what started a grab, such as `Rss`, `Search` or `UserInvokedSearch`."""
        return self.data.get("releaseSource")

    @property
    def reason(self) -> Optional[str]:
        """Returns why a file was deleted or a download failed, `None` on the other events."""
        return self.data.get("reason") or self.data.get("message")


class MediaManagement(Generic):
    """The settings under Settings > Media Management, how files are imported, replaced and deleted."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("recycle_bin", "copy_using_hardlinks", "propers_and_repacks", "set_permissions")

    def __init__(self, data: MediaManagementPayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)

        # An empty `recycle_bin` means a replaced or deleted file is removed for good.
        self.recycle_bin: str = data.get("recycleBin", "")
        self.recycle_bin_cleanup_days: int = data.get("recycleBinCleanupDays", 0)
        self.propers_and_repacks: str = data.get("downloadPropersAndRepacks", "preferAndUpgrade")
        self.delete_empty_folders: bool = data.get("deleteEmptyFolders", False)
        self.copy_using_hardlinks: bool = data.get("copyUsingHardlinks", False)
        self.import_extra_files: bool = data.get("importExtraFiles", False)
        self.extra_file_extensions: list[str] = [entry.strip() for entry in data.get("extraFileExtensions", "").split(",") if entry.strip()]
        self.skip_free_space_check: bool = data.get("skipFreeSpaceCheckWhenImporting", False)

        # In megabytes.
        self.minimum_free_space: int = data.get("minimumFreeSpaceWhenImporting", 0)

        # The permissions set on an imported file, when `set_permissions` is on.
        self.set_permissions: bool = data.get("setPermissionsLinux", False)
        self.chmod_folder: str = data.get("chmodFolder", "")
        self.chown_group: str = data.get("chownGroup", "")

    @property
    def keeps_deleted_files(self) -> bool:
        """Whether a replaced or deleted file is moved to a recycle bin."""
        return bool(self.recycle_bin)


class LogRecord(Generic):
    """One line of Sonarr's own log."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("time", "level", "logger", "message")

    def __init__(self, data: LogRecordPayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.time: Optional[datetime.datetime] = to_datetime(data.get("time"))
        self.level: str = data.get("level", "info")
        self.logger: str = data.get("logger", "Unknown")
        self.message: str = data.get("message", "")
        self.exception: Optional[str] = data.get("exception")
        self.exception_type: Optional[str] = data.get("exceptionType")


class SystemStatus(Generic):
    """The answer to `GET /system/status`; the cheapest proof the key and the URL are both right."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("app_name", "version", "branch", "is_docker")

    def __init__(self, data: SystemStatusPayload) -> None:
        super().__init__(data)
        self.app_name: str = data.get("appName", "Sonarr")
        self.instance_name: str = data.get("instanceName", self.app_name)
        self.version: str = data.get("version", "0.0.0")
        self.branch: str = data.get("branch", "unknown")
        self.os_name: Optional[str] = data.get("osName")
        self.runtime_version: Optional[str] = data.get("runtimeVersion")
        self.is_docker: bool = data.get("isDocker", False)
        self.url_base: str = data.get("urlBase", "")
        self.start_time: Optional[datetime.datetime] = to_datetime(data.get("startTime"))


class Health(Generic):
    """One health warning. An empty `GET /health` is the good case."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("source", "type", "message")

    def __init__(self, data: HealthPayload) -> None:
        super().__init__(data)
        self.source: str = data.get("source", "Unknown")
        self.type: str = data.get("type", "warning")
        self.message: str = data.get("message", "")
        self.wiki_url: Optional[str] = data.get("wikiUrl")

    @property
    def is_error(self) -> bool:
        """Whether this is an error rather than a warning."""
        return self.type.casefold() == "error"


class DiskSpace(Generic):
    """Free and total space for one mount Sonarr can see."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("path", "free_space", "total_space")

    def __init__(self, data: DiskSpacePayload) -> None:
        super().__init__(data)
        self.path: str = data.get("path", "")
        self.label: str = data.get("label", "")
        self.free_space: int = data.get("freeSpace", 0)
        self.total_space: int = data.get("totalSpace", 0)

    @property
    def used_percent(self) -> float:
        """Returns how full the mount is, as a percentage."""
        if self.total_space <= 0:
            return 0.0
        return ((self.total_space - self.free_space) / self.total_space) * 100

    @property
    def free_space_display(self) -> str:
        """Returns `free_space` humanised."""
        return to_size(self.free_space)

    @property
    def total_space_display(self) -> str:
        """Returns `total_space` humanised."""
        return to_size(self.total_space)


class Command(Generic):
    """The receipt from `POST /command`; the work itself happens afterwards, on Sonarr's task queue."""

    _repr_keys: ClassVar[tuple[str, ...]] = ("id", "name", "status")

    def __init__(self, data: CommandPayload) -> None:
        super().__init__(data)
        self.id: int = data.get("id", 0)
        self.name: str = data.get("name", data.get("commandName", "Unknown"))
        self.status: str = data.get("status", "queued")
        self.queued: Optional[datetime.datetime] = to_datetime(data.get("queued"))
        self.started: Optional[datetime.datetime] = to_datetime(data.get("started"))
