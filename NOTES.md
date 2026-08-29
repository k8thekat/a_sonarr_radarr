# CHANGELOG | COMMIT Message Structure **DONT FORGET VERSION BUMPING**
- SYNC before commiting..

```
# "Overall Summary of changes" (DONT INCLUDE VERSION)
- change 1
-- sub change 1

## "ISSUES?"
- change 2
-- sub change 2

## "New?"
- new change 1
-- sub new change 1
```

# Origin

Lifted out of `Kuma_Kuma` on 2026-08-02, where it was written as `async_sonarr/` at the repo root
alongside `extensions/sonarr.py`. Nothing in it ever imported `discord` or the bot's `utils`, so the
move was the directory unchanged plus this scaffolding.

`Kuma_Kuma` consumes it as an editable install until it is published; see the note above the import in
`extensions/sonarr.py`.

# Sonarr API

- API root is `/api/v3`, authenticated with the `X-Api-Key` header. The key is in
  *Settings → General → Security*.
- `GET /series` is un-paginated and returns the whole library, which is why this wrapper caches it and
  subscribes to the SignalR hub rather than re-fetching.
- The hub is at `/signalr/messages` and speaks the ASP.NET Core protocol with a `\x1e` record
  separator, not the older ASP.NET one.
- `add_series` posts the lookup result back with local settings written over it — the same thing
  Sonarr's own UI does.

# `Series` model shared with Radarr

`RadarrAPI` inherits from `SonarrAPI` and overrides class variables (`_library_resource`, port,
SignalR hub messages). The data model is the same `Series` class. Several properties do not map
correctly to Radarr movie payloads:

- `Series.episode_file_count` parses `statistics.episodeFileCount`, which does not exist in a Radarr
  response. It will always be 0.
- `Series.web_url()` hardcodes `/series/{slug}`. Movies need `/movie/{slug}`.
- `Series.tvdb_url` links to TVDB. Radarr movies use TMDB via `_raw["tmdbId"]`.
- `Series.network` is `None` for movies. The studio is at `_raw["studio"]`.
- Radarr movie statuses (`released`, `inCinemas`, `announced`, `deleted`, `tba`) differ from the
  `SeriesStatus` enum. `Series._coerce()` returns raw strings for unknown values, which works.

`Kuma_Kuma`'s cog works around these with helpers (`movie_has_file()`, `movie_web_url()`,
`movie_tmdb_url()`, `movie_studio()`, `MOVIE_STATUS_DISPLAY`) rather than patching the library.
