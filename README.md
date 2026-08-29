# a_sonarr_radarr

An asynchronous Python wrapper for the [Sonarr] and [Radarr] v3 APIs.

__Notable Features__:
- Response payloads are `TypedDict`s; the objects handed back are small dataclass-like wrappers over them.
- Built on `aiohttp`, with support for borrowing an existing `aiohttp.ClientSession`.
- A library cache the [SignalR] hub keeps honest — `GET /series` and `GET /movie` are un-paginated, so
  a large library is several MB of JSON per call. Subscribing to the hub means an import, edit or delete
  updates one entry in place rather than re-fetching everything.
- `Enums` for the values Sonarr and Radarr expect as magic strings (`MonitorType`, `SeriesType`, `CommandName`).
- Known-vulnerability advisories checked against the running Sonarr version; see [Advisories](#advisories).
- Supports use as a context manager. See [Usage](#usage).

---

Special thanks to the [Sonarr] and [Radarr] teams for the APIs and for documenting them.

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

You need the instance URL and the API key from *Settings → General → Security*.

### Sonarr

```python
from a_sonarr_radarr import MonitorType, Series, SonarrAPI

async def sonarr_sample() -> None:
    async with SonarrAPI(base_url="http://localhost:8989", api_key="…") as sonarr:
        # Nothing is requested until something asks for data; `connect()` is the handshake.
        await sonarr.connect()

        # The full library, cached and hub invalidated after the first call.
        library: list[Series] = await sonarr.library()

        # `find` searches what you already have, `lookup` asks Sonarr to search TVDB.
        matches: list[Series] = await sonarr.find(term="Frieren")
        candidates: list[Series] = await sonarr.lookup(term="Frieren")

        # Adding takes a lookup result plus where it goes.
        await sonarr.add_series(
            series=candidates[0],
            root_folder_path="/tv",
            quality_profile_id=1,
            monitor=MonitorType.all,
        )
```

A bare host gets the default port (`8989`) appended, and `url_base=` covers an instance served under a
sub-path.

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

`RadarrAPI` inherits from `SonarrAPI` — the *arr API shape is identical below the resource name.
Use `add_movie`, `search_movie` and `refresh_movie` instead of their `_series` counterparts.

### Live updates

The hub pushes series/movie, queue and command events. `listen()` starts the listener; the library cache
updates itself whether or not you add a callback of your own.

```python
async def on_event(name, action, resource) -> None:
    print(name, action, resource.get("title"))

await sonarr.listen(callback=on_event)
```

### Bringing your own session

```python
sonarr = SonarrAPI(base_url="http://localhost:8989", api_key="…", session=my_session)
```

A borrowed session is never closed by `close()` — only one this library created is its to close. Note
that an `aiohttp_client_cache.CachedSession` is detected and its store bypassed: an HTTP cache in front
of a live library serves stale data that nothing can invalidate.

## Advisories

`check_version()` compares the running Sonarr against a table of known-vulnerable releases and returns
the ones that apply. It answers from the status already fetched, so it costs no request.

```python
safe, advisories = sonarr.check_version()
```

## Credits

- [Sonarr] and [Radarr] for the APIs.
- Written by [k8thekat].

[Sonarr]: https://sonarr.tv/
[Radarr]: https://radarr.video/
[SignalR]: https://learn.microsoft.com/en-us/aspnet/core/signalr/introduction
[k8thekat]: https://github.com/k8thekat
