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

Lifted out of `Kuma_Kuma` on 2026-08-02, where it started life as `async_sonarr/` at the repo root.
Nothing in it ever imported `discord` or the bot's `utils`, so the move was the directory unchanged plus
this scaffolding. It is consumed as an editable install until it is published on PyPI.

# *arr API

- API root is `/api/v3`, authenticated with the `X-Api-Key` header. The key is in
  *Settings → General → Security*.
- `GET /series` (Sonarr) and `GET /movie` (Radarr) are un-paginated and return the whole library,
  which is why this wrapper caches it and subscribes to the SignalR hub rather than re-fetching.
- The hub is at `/signalr/messages` and speaks the ASP.NET Core protocol with a `\x1e` record
  separator, not the older ASP.NET one. The protocol is identical between Sonarr and Radarr; only the
  message names differ (`series`/`episodeFile` vs `movie`/`movieFile`).
- `add_series` posts the lookup result back with local settings written over it, the same thing
  Sonarr's own UI does.

# SignalR architecture

`SignalRClient` is the transport base; it handles negotiation, websocket lifecycle, the JSON protocol
handshake, keepalive pings and reconnection with `ExponentialBackoff`. It knows nothing about what the
hub messages mean.

`SonarrSignalR` and `RadarrSignalR` are thin wrappers that set `_service_name` so logs, error messages
and asyncio task names identify which instance is talking. `SonarrAPI` and `RadarrAPI` select the right
wrapper via the `_signalr_class` class attribute, the same dispatch pattern as the resource path, port and
hub message overrides.

# Hub actions are not what a consumer expects; `_on_event` normalises them

The `action` on a hub body is a trap, confirmed against ~82k captured live events (Sonarr and Radarr):
the hub never sends `created`. An add, an edit and a stats refresh all arrive as `series`/`movie`
`updated`; a first import and a quality upgrade both arrive as `episodefile`/`moviefile` `updated`; and
a grab or a health change arrives only as a bodyless `queue`/`health` `sync`. Keying a notification on
the raw `created` action therefore fires never.

`_on_event` is where the raw stream is turned into meaningful actions before it reaches subscribers:

- a library `updated` for an id not in `_series_cache` is re-labelled `created` (a fresh add). This is
  why `listen()` warms the library first; a cold cache would read every existing entry as an add.
- a file `updated` that raised the parent's file count is re-labelled `created` (a first import); one
  that did not is left `updated` (an upgrade). `_library_file_count` reads `episode_file_count` for
  Sonarr and `has_file` for a Radarr movie, which has at most one file.
- a `queue`/`health` `sync` is diffed against the last-seen id/key set and each genuinely new record is
  re-emitted as its own `created`. The first read after a connect only seeds the baseline, so nothing
  already downloading or already warned about is reported as new.

The raw event is still dispatched as well; the synthesised messages are additional, not a replacement.

# `Series` model shared with Radarr

`RadarrAPI` inherits from `SonarrAPI` and overrides class variables (`_library_resource`, port,
SignalR hub messages). The data model is the same `Series` class. Several properties do not map
correctly to Radarr movie payloads:

- `Series.episode_file_count` parses `statistics.episodeFileCount`, which does not exist in a Radarr
  response. It will always be 0. A movie's single file is `Series.has_file` instead, which is what the
  hub file-import detection reads for Radarr.
- `Series.web_url()` hardcodes `/series/{slug}`. Movies need `/movie/{slug}`.
- `Series.tvdb_url` links to TVDB. Radarr movies use TMDB via `_raw["tmdbId"]`.
- `Series.network` is `None` for movies. The studio is at `_raw["studio"]`.
- Radarr movie statuses (`released`, `inCinemas`, `announced`, `deleted`, `tba`) differ from the
  `SeriesStatus` enum. `Series._coerce()` returns raw strings for unknown values, which works.

A consumer that cares about the movie-only fields works around the rest with its own helpers over
`_raw`, rather than the library growing a second model for what is 90% the same payload.

# Captured responses (test fixtures)

`.responses/` holds reference captures of live Sonarr and Radarr responses, for building and testing the
wrapper against real shapes. All REST captures are read-only `GET`s against `/api/v3`. Large list
responses are trimmed to the first two entries so each file documents structure without carrying a whole
library; `queue` keeps two of its `records`. Everything else is captured whole.

REST (`/api/v3`), where `<svc>` is `sonarr` or `radarr`:

- `<svc>_system_status.json` - `GET system/status`, full.
- `<svc>_health.json` - `GET health`, sample.
- `<svc>_diskspace.json` - `GET diskspace`, sample.
- `<svc>_qualityprofile.json` - `GET qualityprofile`, sample.
- `<svc>_rootfolder.json` - `GET rootfolder`, full.
- `<svc>_queue.json` - `GET queue`, `records` sampled.
- `sonarr_series.json` / `radarr_movie.json` - `GET series` / `GET movie`, library, sampled.
- `<svc>_<resource>_by_id.json` - `GET series/{id}` / `GET movie/{id}`, one library member, full.
- `<svc>_<resource>_lookup.json` - `GET series/lookup` / `GET movie/lookup`, metadata-db shape, sampled.
- `<svc>_downloadclient.json` - `GET downloadclient`, sampled.
- `<svc>_indexer.json` - `GET indexer`, sampled.
- `<svc>_mediamanagement.json` - `GET config/mediamanagement`, full.
- `<svc>_naming.json` - `GET config/naming`, full.
- `<svc>_qualitydefinition.json` - `GET qualitydefinition`, sampled.
- `<svc>_history.json` - `GET history`, one record of each event type, put into one page.
- `<svc>_log.json` - `GET log`, `records` sampled.
- `<svc>_command.json` - `GET command`, the recent commands, sampled.
- `<svc>_wanted_missing.json` - `GET wanted/missing`, `records` sampled.
- `<svc>_release.json` - `GET release` for one missing episode or movie, sampled.
- `sonarr_customformat.json` - `GET customformat`, sampled. The Radarr instance has no custom formats.
- `sonarr_parse.json` - `GET parse` for one release title, full.
- `sonarr_episode.json` / `sonarr_episodefile.json` - `GET episode` / `GET episodefile` for one series, sampled.
- `sonarr_manualimport.json` - `GET manualimport` for one finished download, sampled.

Sonarr and Radarr send a provider's `password` and `apiKey` settings as `********`. The captures mask its
`username` the same way.

`python capture_responses.py` rewrites the captures from `downloadclient` down, from the Sonarr and the
Radarr instance in `.local.ini`.
- `-release` rewrites the `release` capture too. It runs an interactive search, which asks each indexer.
- `manualimport` is only rewritten while a finished download waits on an import.
- The older captures (`system_status` to `lookup`, and `signalr_messages.json`) are left as they are.

SignalR (`receiveMessage`): `signalr_messages.json` holds real hub-message envelopes. The important
structural fact is that the argument carries only `name` and `body` at the top level; `action` and
`resource` sit one level down under `body`, and `resource` is absent on a `sync`. A message `resource`
matches the matching REST payload. See the action-normalisation note above for why the raw `action` is
not what a consumer keys on.
