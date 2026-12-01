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

from typing import Any, NotRequired, Required, TypedDict, Union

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
    "MediaInfoPayload",
    "MissingPage",
    "QualityModel",
    "QualityPayload",
    "QualityProfileItem",
    "QualityProfilePayload",
    "QualityRevision",
    "QueuePage",
    "QueueRecordPayload",
    "QueueStatusMessage",
    "RatingsPayload",
    "ReleaseEpisodeInfo",
    "ReleasePayload",
    "ReleaseRejection",
    "RootFolderPayload",
    "SceneMapping",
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


class QualityPayload(TypedDict):
    """One quality, eg. `WEBDL-1080p`, as a :class:`QualityModel` and a quality profile item carry it."""

    id: int
    name: str
    source: NotRequired[str]
    resolution: NotRequired[int]
    # Radarr only, `remux` on a remux and `none` on most qualities.
    modifier: NotRequired[str]


class QualityRevision(TypedDict):
    version: int
    real: int
    isRepack: bool


class QualityModel(TypedDict):
    """The `quality` key on an episode file, a queue record and a release."""

    quality: QualityPayload
    revision: NotRequired[QualityRevision]


class RatingSource(TypedDict):
    """One site's rating of a movie, an entry of Radarr's `ratings`. `type` is `user` or `critic`."""

    votes: int
    value: float
    type: str


class RatingsPayload(TypedDict):
    """`ratings` on a series or a movie.

    Sonarr sends a single `votes` and `value`. Radarr sends a rating per site in their place.
    """

    votes: NotRequired[int]
    value: NotRequired[float]
    imdb: NotRequired[RatingSource]
    tmdb: NotRequired[RatingSource]
    metacritic: NotRequired[RatingSource]
    rottenTomatoes: NotRequired[RatingSource]
    trakt: NotRequired[RatingSource]


class AlternateTitle(TypedDict):
    title: str
    seasonNumber: NotRequired[int]
    sceneSeasonNumber: NotRequired[int]
    sceneOrigin: NotRequired[str]
    comment: NotRequired[str]
    # Radarr only.
    id: NotRequired[int]
    movieMetadataId: NotRequired[int]
    sourceType: NotRequired[str]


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

    # Radarr sends `movieFileCount`, `sizeOnDisk` and `releaseGroups` only.
    seasonCount: NotRequired[int]
    episodeFileCount: NotRequired[int]
    episodeCount: NotRequired[int]
    totalEpisodeCount: NotRequired[int]
    sizeOnDisk: int
    percentOfEpisodes: NotRequired[float]
    releaseGroups: NotRequired[list[str]]
    movieFileCount: NotRequired[int]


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
    # A Radarr movie has no `tvdbId`, a movie is keyed on `tmdbId`.
    tvdbId: NotRequired[int]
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

    # The keys below are on a Radarr movie only.
    originalTitle: NotRequired[str]
    secondaryYear: NotRequired[int]
    secondaryYearSourceId: NotRequired[int]
    sizeOnDisk: NotRequired[int]
    inCinemas: NotRequired[str]
    physicalRelease: NotRequired[str]
    digitalRelease: NotRequired[str]
    releaseDate: NotRequired[str]
    lastSearchTime: NotRequired[str]
    website: NotRequired[str]
    youTubeTrailerId: NotRequired[str]
    studio: NotRequired[str]
    folderName: NotRequired[str]
    popularity: NotRequired[float]
    collection: NotRequired[MovieCollection]
    # `announced`, `inCinemas` or `released`, the point from which Radarr searches for the movie.
    minimumAvailability: NotRequired[str]
    # Whether the movie has reached its `minimumAvailability`.
    isAvailable: NotRequired[bool]
    movieFileId: NotRequired[int]
    movieFile: NotRequired[MovieFilePayload]


class MediaInfoPayload(TypedDict):
    """What Sonarr read out of an imported file. `audioLanguages` and `subtitles` are `/` separated codes."""

    audioBitrate: NotRequired[int]
    audioChannels: NotRequired[float]
    audioCodec: NotRequired[str]
    audioLanguages: NotRequired[str]
    audioStreamCount: NotRequired[int]
    videoBitDepth: NotRequired[int]
    videoBitrate: NotRequired[int]
    videoCodec: NotRequired[str]
    videoFps: NotRequired[float]
    videoDynamicRange: NotRequired[str]
    videoDynamicRangeType: NotRequired[str]
    resolution: NotRequired[str]
    runTime: NotRequired[str]
    scanType: NotRequired[str]
    subtitles: NotRequired[str]


class CustomFormatRef(TypedDict):
    """A custom format a release, file or queue record matched, by ID and name.

    The entry on a release from `GET /release` is the only capture to date.
    """

    id: int
    name: str


class ProfileFormatItem(TypedDict):
    """The score a quality profile gives a custom format, from the profile's `formatItems`.

    `format` is the ID of the custom format. A new custom format lands in each profile with a score of 0.
    """

    format: int
    name: str
    score: int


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
    sceneName: NotRequired[str]
    releaseGroup: NotRequired[str]
    quality: NotRequired[QualityModel]
    mediaInfo: NotRequired[MediaInfoPayload]
    languages: NotRequired[list[LanguagePayload]]
    customFormats: NotRequired[list[CustomFormatRef]]
    customFormatScore: NotRequired[int]
    indexerFlags: NotRequired[int]
    releaseType: NotRequired[str]
    qualityCutoffNotMet: NotRequired[bool]


class MovieCollection(TypedDict):
    """The collection a Radarr movie belongs to, by its title and TMDB ID."""

    title: str
    tmdbId: int


class MovieFilePayload(TypedDict):
    """The file on disk backing a Radarr movie, `movieFile` on a movie that has a file."""

    id: Required[int]
    movieId: NotRequired[int]
    relativePath: NotRequired[str]
    path: NotRequired[str]
    originalFilePath: NotRequired[str]
    size: NotRequired[int]
    dateAdded: NotRequired[str]
    sceneName: NotRequired[str]
    releaseGroup: NotRequired[str]
    edition: NotRequired[str]
    quality: NotRequired[QualityModel]
    mediaInfo: NotRequired[MediaInfoPayload]
    languages: NotRequired[list[LanguagePayload]]
    customFormatScore: NotRequired[int]
    indexerFlags: NotRequired[int]
    qualityCutoffNotMet: NotRequired[bool]


class EpisodePayload(TypedDict):
    """The shape returned by `/episode` and `/episode/{id}`, and carried by an `episode` hub message.

    `episodeFile` is only populated when the episode was requested with `includeEpisodeFile`; an
    unaired or unimported episode has no file at all, so the key is absent rather than `null`.

    `series` is only populated by `/wanted/missing` when it was asked for with `includeSeries`.
    """

    id: Required[int]
    seriesId: Required[int]
    tvdbId: NotRequired[int]
    episodeFileId: NotRequired[int]
    seasonNumber: Required[int]
    episodeNumber: Required[int]
    absoluteEpisodeNumber: NotRequired[int]
    sceneAbsoluteEpisodeNumber: NotRequired[int]
    sceneEpisodeNumber: NotRequired[int]
    sceneSeasonNumber: NotRequired[int]
    unverifiedSceneNumbering: NotRequired[bool]
    title: NotRequired[str]
    airDate: NotRequired[str]
    airDateUtc: NotRequired[str]
    lastSearchTime: NotRequired[str]
    overview: NotRequired[str]
    hasFile: NotRequired[bool]
    monitored: NotRequired[bool]
    runtime: NotRequired[int]
    finaleType: NotRequired[str]
    episodeFile: NotRequired[EpisodeFilePayload]
    series: NotRequired[SeriesPayload]


class QualityProfileItem(TypedDict):
    """One row of a quality profile, either a single quality or a named group of rows."""

    id: NotRequired[int]
    name: NotRequired[str]
    quality: NotRequired[QualityPayload]
    items: list[QualityProfileItem]
    allowed: bool


class QualityProfilePayload(TypedDict):
    id: int
    name: str
    upgradeAllowed: NotRequired[bool]
    cutoff: NotRequired[int]
    items: NotRequired[list[QualityProfileItem]]
    minFormatScore: NotRequired[int]
    cutoffFormatScore: NotRequired[int]
    minUpgradeFormatScore: NotRequired[int]
    formatItems: NotRequired[list[ProfileFormatItem]]


class RootFolderPayload(TypedDict):
    id: int
    path: str
    accessible: NotRequired[bool]
    freeSpace: NotRequired[int]
    unmappedFolders: NotRequired[list[dict[str, Any]]]


class QueueStatusMessage(TypedDict):
    """Why a queue record is held up. `title` is the file or release the `messages` are about."""

    title: NotRequired[str]
    messages: NotRequired[list[str]]


class QueueRecordPayload(TypedDict):
    """One active or stalled download.

    `size` and `sizeleft` are bytes; the difference is what has landed, which is the only way to get a
    progress figure - Sonarr does not send a percentage.
    """

    id: int
    seriesId: NotRequired[int]
    episodeId: NotRequired[int]
    seasonNumber: NotRequired[int]
    # Radarr only, in place of `seriesId` and `episodeId`.
    movieId: NotRequired[int]
    languages: NotRequired[list[LanguagePayload]]
    quality: NotRequired[QualityModel]
    customFormats: NotRequired[list[CustomFormatRef]]
    customFormatScore: NotRequired[int]
    title: NotRequired[str]
    status: NotRequired[str]
    size: NotRequired[float]
    sizeleft: NotRequired[float]
    timeleft: NotRequired[str]
    estimatedCompletionTime: NotRequired[str]
    added: NotRequired[str]
    trackedDownloadStatus: NotRequired[str]
    trackedDownloadState: NotRequired[str]
    statusMessages: NotRequired[list[QueueStatusMessage]]
    errorMessage: NotRequired[str]
    downloadId: NotRequired[str]
    downloadClient: NotRequired[str]
    downloadClientHasPostImportCategory: NotRequired[bool]
    protocol: NotRequired[str]
    indexer: NotRequired[str]
    outputPath: NotRequired[str]
    episodeHasFile: NotRequired[bool]
    # The series and episode, or on Radarr the movie, when the queue was asked to embed them.
    series: NotRequired[SeriesPayload]
    episode: NotRequired[EpisodePayload]
    movie: NotRequired[SeriesPayload]


class QueuePage(TypedDict):
    """`GET /queue` is the one paginated endpoint this wrapper touches."""

    page: int
    pageSize: int
    totalRecords: int
    sortKey: NotRequired[str]
    sortDirection: NotRequired[str]
    records: list[QueueRecordPayload]


class MissingPage(TypedDict):
    """One page of `GET /wanted/missing`, the monitored episodes that aired and have no file."""

    page: int
    pageSize: int
    totalRecords: int
    sortKey: NotRequired[str]
    sortDirection: NotRequired[str]
    records: list[EpisodePayload]


class MissingMoviePage(TypedDict):
    """One page of Radarr's `GET /wanted/missing`, the monitored movies that have no file."""

    page: int
    pageSize: int
    totalRecords: int
    sortKey: NotRequired[str]
    sortDirection: NotRequired[str]
    records: list[SeriesPayload]


class ReleaseRejection(TypedDict):
    """One reason Sonarr turned a release down, in the object form newer builds send."""

    message: NotRequired[str]
    reason: NotRequired[str]
    type: NotRequired[str]


class ReleaseEpisodeInfo(TypedDict):
    """One episode Sonarr matched a release to, from the release's `mappedEpisodeInfo`."""

    id: int
    seasonNumber: int
    episodeNumber: int
    absoluteEpisodeNumber: NotRequired[int]
    title: NotRequired[str]


class SceneMapping(TypedDict):
    """The alias Sonarr matched a release title through, when the title was not the series' own."""

    title: NotRequired[str]
    seasonNumber: NotRequired[int]
    sceneSeasonNumber: NotRequired[int]


class ReleasePayload(TypedDict):
    """One search result from `GET /release`, with the verdict Sonarr reached on it.

    `quality` nests the same way it does on an episode file. `rejections` is an array of plain strings
    on Sonarr 4.0 and an array of :class:`ReleaseRejection` objects on newer builds.

    Radarr answers `GET /release` with the same shape. A movie release holds `movieTitles`,
    `mappedMovieId`, `tmdbId` and `edition`, and none of the series and episode keys.
    """

    guid: Required[str]
    title: Required[str]
    indexerId: NotRequired[int]
    indexer: NotRequired[str]
    protocol: NotRequired[str]
    size: NotRequired[int]
    age: NotRequired[int]
    ageHours: NotRequired[float]
    ageMinutes: NotRequired[float]
    publishDate: NotRequired[str]
    infoUrl: NotRequired[str]
    commentUrl: NotRequired[str]
    downloadUrl: NotRequired[str]
    magnetUrl: NotRequired[str]
    infoHash: NotRequired[str]
    seeders: NotRequired[int]
    leechers: NotRequired[int]
    # A number on Sonarr, a list of flag names such as `G_Freeleech` on Radarr 5.14.
    indexerFlags: NotRequired[Union[int, list[str]]]
    releaseGroup: NotRequired[str]
    releaseHash: NotRequired[str]
    seriesTitle: NotRequired[str]
    tvdbId: NotRequired[int]
    tvRageId: NotRequired[int]
    # Radarr sends the IMDb ID as a number without the `tt`.
    imdbId: NotRequired[Union[str, int]]
    tmdbId: NotRequired[int]
    movieTitles: NotRequired[list[str]]
    mappedMovieId: NotRequired[int]
    edition: NotRequired[str]
    quality: NotRequired[QualityModel]
    qualityWeight: NotRequired[int]
    languages: NotRequired[list[LanguagePayload]]
    languageWeight: NotRequired[int]
    customFormats: NotRequired[list[CustomFormatRef]]
    customFormatScore: NotRequired[int]
    releaseWeight: NotRequired[int]
    sceneSource: NotRequired[bool]
    sceneMapping: NotRequired[SceneMapping]
    fullSeason: NotRequired[bool]
    seasonNumber: NotRequired[int]
    episodeNumbers: NotRequired[list[int]]
    absoluteEpisodeNumbers: NotRequired[list[int]]
    mappedSeriesId: NotRequired[int]
    mappedSeasonNumber: NotRequired[int]
    mappedEpisodeNumbers: NotRequired[list[int]]
    mappedAbsoluteEpisodeNumbers: NotRequired[list[int]]
    mappedEpisodeInfo: NotRequired[list[ReleaseEpisodeInfo]]
    isAbsoluteNumbering: NotRequired[bool]
    isDaily: NotRequired[bool]
    isPossibleSpecialEpisode: NotRequired[bool]
    special: NotRequired[bool]
    episodeRequested: NotRequired[bool]
    downloadAllowed: NotRequired[bool]
    approved: NotRequired[bool]
    temporarilyRejected: NotRequired[bool]
    rejected: NotRequired[bool]
    rejections: NotRequired[list[Union[str, ReleaseRejection]]]


class QualityDefinitionPayload(TypedDict):
    """The size limits of one quality, from `GET /qualitydefinition`.

    The sizes are megabytes per minute of runtime. Sonarr leaves `maxSize` and `preferredSize` out
    of a quality that has no upper limit.
    """

    id: int
    quality: QualityPayload
    title: str
    weight: int
    minSize: float
    maxSize: NotRequired[float]
    preferredSize: NotRequired[float]


class ProviderFieldOption(TypedDict):
    """One choice of a `select` field, from the field's `selectOptions`."""

    value: int
    name: str
    order: int
    hint: NotRequired[str]
    dividerAfter: NotRequired[bool]


class ProviderField(TypedDict):
    """One setting of an indexer or of a custom format condition, a row of its form in the web panel.

    `name` is the setting's key, and `value` holds what was entered. Sonarr leaves `value` out of a
    setting that is empty.
    """

    order: int
    name: str
    label: str
    # The form control. `textbox`, `number`, `checkbox` and `select` are the ones seen.
    type: str
    # `apiKey` marks a secret, the others seen are `normal`.
    privacy: str
    advanced: bool
    isFloat: bool
    value: NotRequired[Union[str, int, bool, list[int]]]
    unit: NotRequired[str]
    helpText: NotRequired[str]
    # Radarr links a setting to its wiki page.
    helpLink: NotRequired[str]
    selectOptions: NotRequired[list[ProviderFieldOption]]
    selectOptionsProviderAction: NotRequired[str]


class IndexerPayload(TypedDict):
    """One indexer from `GET /indexer`.

    A `PUT /indexer/{id}` takes the same object back, with the changed entries in `fields`.
    """

    id: int
    name: str
    # The kind of indexer. `Newznab`, `Torznab` and `Nyaa` are the ones seen.
    implementation: str
    implementationName: str
    configContract: str
    infoLink: str
    # `torrent` or `usenet`.
    protocol: str
    priority: int
    enableRss: bool
    enableAutomaticSearch: bool
    enableInteractiveSearch: bool
    supportsRss: bool
    supportsSearch: bool
    # Sonarr only.
    seasonSearchMaximumSingleEpisodeAge: NotRequired[int]
    downloadClientId: int
    tags: list[int]
    fields: list[ProviderField]


class CustomFormatCondition(TypedDict):
    """One condition of a custom format, from the format's `specifications`.

    `implementation` is the kind of condition, `ReleaseTitleSpecification` matches the `value` field
    as a regular expression against the release title.
    """

    name: str
    implementation: str
    implementationName: str
    infoLink: str
    negate: bool
    required: bool
    fields: list[ProviderField]


class CustomFormatPayload(TypedDict):
    """One custom format from `GET /customformat`, a named set of conditions a quality profile can score."""

    id: int
    name: str
    includeCustomFormatWhenRenaming: bool
    specifications: list[CustomFormatCondition]


class ParsedSeriesTitle(TypedDict):
    """The series name Sonarr read out of a release title, with and without the year."""

    title: str
    titleWithoutYear: str
    year: int


class ParsedEpisodeInfo(TypedDict):
    """What Sonarr read out of a release title, before the title is matched to a series."""

    releaseTitle: str
    seriesTitle: str
    seriesTitleInfo: ParsedSeriesTitle
    quality: QualityModel
    seasonNumber: int
    episodeNumbers: list[int]
    absoluteEpisodeNumbers: list[int]
    specialAbsoluteEpisodeNumbers: list[int]
    airDate: NotRequired[str]
    languages: list[LanguagePayload]
    fullSeason: bool
    isPartialSeason: bool
    isMultiSeason: bool
    isSeasonExtra: bool
    isSplitEpisode: bool
    isMiniSeries: bool
    special: bool
    # Left out of a title that names no release group.
    releaseGroup: NotRequired[str]
    releaseHash: str
    seasonPart: int
    releaseTokens: str
    isDaily: bool
    isAbsoluteNumbering: bool
    isPossibleSpecialEpisode: bool
    isPossibleSceneSeasonSpecial: bool
    releaseType: str


class ParsePayload(TypedDict):
    """The answer of `GET /parse`, how Sonarr reads one release title.

    Sonarr leaves `parsedEpisodeInfo` out of a title the parser can't read, and `series` out of a
    title that matches no series in the library. `customFormatScore` is the score in the matched
    series' quality profile.
    """

    title: str
    parsedEpisodeInfo: NotRequired[ParsedEpisodeInfo]
    series: NotRequired[SeriesPayload]
    episodes: NotRequired[list[EpisodePayload]]
    languages: NotRequired[list[LanguagePayload]]
    customFormats: NotRequired[list[CustomFormatRef]]
    customFormatScore: int


class ReleaseProfilePayload(TypedDict):
    """One release profile from `GET /releaseprofile`, the terms a release title must or must not hold.

    An `indexerId` of 0 applies the profile to every indexer.
    """

    id: int
    name: str
    enabled: bool
    required: list[str]
    ignored: list[str]
    indexerId: int
    tags: list[int]


class DownloadClientPayload(TypedDict):
    """One download client from `GET /downloadclient`.

    `removeCompletedDownloads` is the switch that has Sonarr take a finished download out of the
    client once the client reports it stopped, which for a torrent is after its seed limits.
    """

    id: int
    name: str
    enable: bool
    # `torrent` or `usenet`.
    protocol: str
    priority: int
    removeCompletedDownloads: bool
    removeFailedDownloads: bool
    # The kind of client. `Transmission` and `Nzbget` are the ones seen.
    implementation: str
    implementationName: str
    configContract: str
    infoLink: str
    tags: list[int]
    fields: list[ProviderField]


class ManualImportPayload(TypedDict):
    """One file inside a finished download, from `GET /manualimport`, with the episode Sonarr matched it to.

    Sonarr leaves `series` and `episodes` out of a file it could not match, `releaseGroup` out of a
    file name without a group, and `folderName` out of a download that is a single file.
    `rejections` holds the reasons the automatic import turned the file down, a `ManualImport`
    command imports the file anyway.

    Sonarr 4.0.20 answers a `downloadId` that is still downloading with a 500.
    """

    id: int
    path: str
    relativePath: str
    folderName: NotRequired[str]
    name: str
    size: int
    series: NotRequired[SeriesPayload]
    seasonNumber: NotRequired[int]
    episodes: NotRequired[list[EpisodePayload]]
    releaseGroup: NotRequired[str]
    quality: QualityModel
    languages: list[LanguagePayload]
    qualityWeight: int
    downloadId: NotRequired[str]
    customFormats: list[CustomFormatRef]
    customFormatScore: int
    indexerFlags: int
    # `singleEpisode`, `multiEpisode`, `seasonPack` or `unknown`.
    releaseType: str
    rejections: list[ReleaseRejection]


class ManualImportFile(TypedDict):
    """One entry of `files` in the body of a `ManualImport` command, built from a :class:`ManualImportPayload`."""

    path: str
    folderName: NotRequired[str]
    seriesId: int
    episodeIds: list[int]
    quality: QualityModel
    languages: list[LanguagePayload]
    releaseGroup: NotRequired[str]
    indexerFlags: int
    releaseType: NotRequired[str]
    downloadId: NotRequired[str]


class HistoryRecordPayload(TypedDict):
    """One event from `GET /history`.

    `eventType` is `grabbed`, `downloadFolderImported`, `downloadFailed`, `episodeFileDeleted`,
    `episodeFileRenamed` or `downloadIgnored`. The keys of `data` change with the event, a grab holds
    `indexer`, `releaseSource` and `downloadClient`, an import holds `droppedPath` and `importedPath`.
    `series` and `episode` come with `includeSeries` and `includeEpisode`.

    Radarr sends `movieId` in place of `seriesId` and `episodeId`, `movie` with `includeMovie`, and
    names the file events `movieFileDeleted` and `movieFileRenamed`.
    """

    id: int
    episodeId: NotRequired[int]
    seriesId: NotRequired[int]
    movieId: NotRequired[int]
    sourceTitle: str
    languages: list[LanguagePayload]
    quality: QualityModel
    customFormats: list[CustomFormatRef]
    customFormatScore: int
    qualityCutoffNotMet: bool
    date: str
    downloadId: NotRequired[str]
    eventType: str
    data: dict[str, Union[str, None]]
    episode: NotRequired[EpisodePayload]
    series: NotRequired[SeriesPayload]
    movie: NotRequired[SeriesPayload]


class HistoryPage(TypedDict):
    """A page of `GET /history`, newest first when sorted by `date` descending."""

    page: int
    pageSize: int
    totalRecords: int
    sortKey: NotRequired[str]
    sortDirection: NotRequired[str]
    records: list[HistoryRecordPayload]


class MediaManagementPayload(TypedDict):
    """The answer of `GET /config/mediamanagement`, the settings under Settings > Media Management.

    An empty `recycleBin` means a replaced or deleted episode file is removed for good.
    Radarr names the episode and series keys after movies, and adds two keys.
    """

    id: int
    autoUnmonitorPreviouslyDownloadedEpisodes: NotRequired[bool]
    autoUnmonitorPreviouslyDownloadedMovies: NotRequired[bool]
    recycleBin: str
    recycleBinCleanupDays: int
    # `preferAndUpgrade`, `doNotUpgrade` or `doNotPrefer`.
    downloadPropersAndRepacks: str
    createEmptySeriesFolders: NotRequired[bool]
    createEmptyMovieFolders: NotRequired[bool]
    deleteEmptyFolders: bool
    fileDate: str
    rescanAfterRefresh: str
    setPermissionsLinux: bool
    chmodFolder: str
    chownGroup: str
    episodeTitleRequired: NotRequired[str]
    autoRenameFolders: NotRequired[bool]
    pathsDefaultStatic: NotRequired[bool]
    skipFreeSpaceCheckWhenImporting: bool
    minimumFreeSpaceWhenImporting: int
    copyUsingHardlinks: bool
    useScriptImport: bool
    scriptImportPath: str
    importExtraFiles: bool
    extraFileExtensions: str
    enableMediaInfo: bool


class NamingConfigPayload(TypedDict):
    """The answer of `GET /config/naming`, the file and folder name settings under Settings > Media Management.

    Sonarr and Radarr share three keys. The rest belong to a single app.
    """

    id: int
    replaceIllegalCharacters: bool
    # Sonarr sends a number, `4` is "Smart Replace". Radarr sends a word, eg. `delete`.
    colonReplacementFormat: Union[int, str]
    renameEpisodes: NotRequired[bool]
    customColonReplacementFormat: NotRequired[str]
    # How a file holding several episodes is numbered. `0` is "Extend", `S01E01-02-03`.
    multiEpisodeStyle: NotRequired[int]
    standardEpisodeFormat: NotRequired[str]
    dailyEpisodeFormat: NotRequired[str]
    animeEpisodeFormat: NotRequired[str]
    seriesFolderFormat: NotRequired[str]
    seasonFolderFormat: NotRequired[str]
    specialsFolderFormat: NotRequired[str]
    renameMovies: NotRequired[bool]
    standardMovieFormat: NotRequired[str]
    movieFolderFormat: NotRequired[str]


class LogRecordPayload(TypedDict):
    """One line of Sonarr's own log, from the `records` of `GET /log`."""

    id: int
    time: str
    level: str
    logger: str
    message: str
    exception: NotRequired[str]
    exceptionType: NotRequired[str]


class LogPage(TypedDict):
    """One page of `GET /log`."""

    page: int
    pageSize: int
    sortKey: str
    sortDirection: str
    totalRecords: int
    records: list[LogRecordPayload]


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
    startupPath: str
    urlBase: str
    mode: str
    authentication: str
    runtimeName: str
    databaseType: str
    databaseVersion: str
    migrationVersion: int
    packageVersion: str
    packageAuthor: str
    packageUpdateMechanism: str
    isAdmin: bool
    isDebug: bool
    isUserInteractive: bool
    isNetCore: bool
    isLinux: bool
    isOsx: bool
    isWindows: bool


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


class CommandBody(TypedDict, total=False):
    """The `body` of a command, the options it ran with.

    A command adds its own keys beside these, eg. `seriesId` on a series search.
    """

    name: str
    trigger: str
    sendUpdatesToClient: bool
    updateScheduledTask: bool
    requiresDiskAccess: bool
    isExclusive: bool
    # Radarr only.
    isTypeExclusive: bool
    isLongRunning: bool
    suppressMessages: bool
    # Only on a scheduled task.
    lastExecutionTime: str
    lastStartTime: str
    # What the command reports when it ends, eg. `Completed`.
    completionMessage: str
    # Radarr's `RefreshMovie` sends these two.
    movieIds: list[int]
    isNewMovie: bool


class CommandPayload(TypedDict, total=False):
    """The accepted-command receipt from `POST /command`; `status` is `queued` at this point."""

    id: int
    name: str
    commandName: str
    status: str
    queued: str
    started: str
    trigger: str
    # `GET /command` lists the recent commands with the keys below as well.
    body: CommandBody
    # `high`, `normal` or `low`.
    priority: str
    # `successful` or `unsuccessful`, `unknown` until the command ends.
    result: str
    # The last progress line of the command, eg. `Manually imported 1 files`.
    message: str
    ended: str
    # How long it ran, as `HH:MM:SS.fffffff`.
    duration: str
    stateChangeTime: str
    sendUpdatesToClient: bool
    updateScheduledTask: bool
    # Only on a scheduled task.
    lastExecutionTime: str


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
