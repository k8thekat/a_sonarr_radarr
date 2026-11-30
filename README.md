# a_sonarr_radarr

An asynchronous Python wrapper for the [Sonarr] and [Radarr] v3 APIs.

## Key Features

- Pythonic API wrapper using `async` and `await`.
- Response payloads are `TypedDict`s, and the objects you get back are small wrappers over them.
- Built on `aiohttp`; you can hand it a session you already have or let it make its own.
- A library cache the [SignalR] hub keeps up to date, so a big library is not re-fetched on every read.
- Live events for adds, imports, upgrades, grabs and health warnings, with the actions normalised so
  you can act on them directly. See [Live updates](#live-updates).
- `Enum`s for the values Sonarr and Radarr expect as magic strings (`MonitorType`, `SeriesType`,
  `CommandName`).
- Known-vulnerability advisories checked against the running Sonarr version. See [Advisories](#advisories).

## Table of Contents

- [Installation](#installation)
- [Usage](#usage)
  - [Sonarr](#sonarr)
  - [Radarr](#radarr)
  - [Live updates](#live-updates)
  - [Bringing your own session](#bringing-your-own-session)
- [Advisories](#advisories)
- [Credits](#credits)

## Installation

`pip install a_sonarr_radarr`

## Usage

You need the instance URL and the API key from *Settings -> General -> Security*.

### Sonarr

```python
from a_sonarr_radarr import MonitorType, Series, SonarrAPI

async def sonarr_sample() -> None:
    async with SonarrAPI(base_url="http://localhost:8989", api_key="…") as sonarr:
        # Nothing is requested until you ask for data; connect() does the first handshake.
        await sonarr.connect()

        # The full library. Cached after the first call and kept current by the hub.
        library: list[Series] = await sonarr.library()

        # find() searches what you already have; lookup() asks Sonarr to search TVDB for you.
        matches: list[Series] = await sonarr.find(term="Frieren")
        candidates: list[Series] = await sonarr.lookup(term="Frieren")

        # Adding takes a lookup result plus where it should go.
        await sonarr.add_series(
            series=candidates[0],
            root_folder_path="/tv",
            quality_profile_id=1,
            monitor=MonitorType.all,
        )
```

A bare host gets the default port (`8989`) added for you, and `url_base=` covers an instance served
under a sub-path.

#### Missing episodes

```python
from a_sonarr_radarr import Episode, QueueRecord, Release, SonarrAPI

async def missing_sample() -> None:
    async with SonarrAPI(base_url="http://localhost:8989", api_key="...") as sonarr:
        # The monitored episodes that have aired and have no file.
        missing: list[Episode] = await sonarr.missing()

        # The queue says which of them are already downloading.
        queue: list[QueueRecord] = await sonarr.queue()
        queued: set[int] = {record.episode_id for record in queue}

        for episode in missing:
            if episode.id in queued:
                continue
            # What the indexers have for the episode, and why Sonarr did not grab each release.
            # Nothing is grabbed, and each call can take a minute or more.
            releases: list[Release] = await sonarr.releases(episode_id=episode.id)
            for release in releases:
                print(release.title, release.quality, release.approved, release.rejections)
```

`missing()` and `releases()` are Sonarr only for now.

#### Settings and the log

```python
from a_sonarr_radarr import CustomFormat, Indexer, LogRecord, ParseResult, QualityDefinition, SonarrAPI

async def settings_sample() -> None:
    async with SonarrAPI(base_url="http://localhost:8989", api_key="...") as sonarr:
        # The indexers and their form settings. An API key is left out of `settings`.
        indexers: list[Indexer] = await sonarr.indexers()
        print([(indexer.name, indexer.priority, indexer.settings.get("categories")) for indexer in indexers])

        # The size limits per quality, in megabytes per minute of runtime.
        limits: list[QualityDefinition] = await sonarr.quality_definitions()
        formats: list[CustomFormat] = await sonarr.custom_formats()

        # How Sonarr reads a release title, and which custom formats the title falls under. No search is run.
        result: ParseResult = await sonarr.parse("Some.Show.S01E04.1080p.BluRay.x264-GRP")
        print(result.quality, result.episode_numbers, result.custom_formats, result.custom_format_score)

        # The newest warnings and errors from Sonarr's own log.
        lines: list[LogRecord] = await sonarr.logs(level="warn", limit=50)
```

`parse()` and `release_profiles()` are Sonarr only.

### Radarr

```python
from a_sonarr_radarr import RadarrAPI, Series

async def radarr_sample() -> None:
    async with RadarrAPI(base_url="http://localhost:7878", api_key="…") as radarr:
        await radarr.connect()

        library: list[Series] = await radarr.library()
        candidates: list[Series] = await radarr.lookup(term="Interstellar")

        await radarr.add_movie(
            movie=candidates[0],
            root_folder_path="/movies",
            quality_profile_id=1,
        )
```

`RadarrAPI` inherits from `SonarrAPI`; the *arr API is the same shape below the resource name. Use
`add_movie`, `search_movie` and `refresh_movie` in place of their `_series` counterparts.

### Live updates

`listen()` subscribes to the hub. It warms the library first, then keeps the cache current on its own
whether or not you pass a callback.

The catch with the raw hub: Sonarr and Radarr never send a `created` action. An add, an edit and a
stats refresh all come through as `updated`, and a grab or a health change comes through only as a
body-less `sync`. Keying on the raw action gets you nothing useful, so the wrapper sorts it out for you
before your callback runs:

- `created` is a series/movie you just added, or a file that just imported.
- `updated` is an edit, a metadata refresh, or a quality upgrade of a file you already had.
- `deleted` is a series/movie removed.
- a `queue` message with `created` is a new grab (a download just started).
- a `health` message with `created` is a new health warning.

```python
from a_sonarr_radarr import SignalRAction, SignalRMessage

async def on_event(name, action, resource) -> None:
    if name in {SignalRMessage.series, SignalRMessage.movie} and action is SignalRAction.created:
        print("Added:", resource.get("title"))

await sonarr.listen(callback=on_event)
```

Series/movie and file messages carry the sorted-out action in place. Queue and health only tell you
"something changed", so the wrapper re-reads and sends one `created` per genuinely new record; the raw
`sync` still arrives ahead of them.

### Bringing your own session

```python
sonarr = SonarrAPI(base_url="http://localhost:8989", api_key="…", session=my_session)
```

A session you passed in is never closed by `close()`; only one the wrapper made is its to close. An
`aiohttp_client_cache.CachedSession` is spotted and its store bypassed, since an HTTP cache in front of
a live library just serves stale data nothing can invalidate.

## Advisories

`check_version()` compares the running Sonarr against a table of known-vulnerable releases and hands
back the ones that apply. It reads the status `connect()` already fetched, so it costs no request.

```python
safe, advisories = sonarr.check_version()
```

## Credits

- [Sonarr] and [Radarr] for the APIs, and for documenting them.
- Written by [k8thekat].

[Sonarr]: https://sonarr.tv/
[Radarr]: https://radarr.video/
[SignalR]: https://learn.microsoft.com/en-us/aspnet/core/signalr/introduction
[k8thekat]: https://github.com/k8thekat
