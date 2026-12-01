# Version - 1.2.0.dev3 - [82c5313](https://github.com/k8thekat/a_sonarr_radarr/commit/82c5313)
## Response captures and type fixes
- *Claude AI-Assisted*
- Bumped the version to `1.2.0.dev3`.

### capture_responses.py
- Added a script that saves live responses into `.responses/`.
	- Lists are cut to two entries and secrets are masked.
	- `-release` adds the interactive search capture.

### _types.py
- Added `NamingConfigPayload` for `GET /config/naming`.
- Added `CommandBody` and the `GET /command` keys to `CommandPayload`.
- Added `helpLink` to `ProviderField`.
- Made `seasonSearchMaximumSingleEpisodeAge` optional on `IndexerPayload`.
	- Radarr leaves it out.
- Made `releaseGroup` optional on `ParsedEpisodeInfo`.

### NOTES.md
- Listed the new captures and how to rewrite them.

### TODO.md
- Updated the testing entry after the live run.
- Removed the capture entry.
- Added entries for a command list method and a naming settings method.

## neko_devkit 0.4.0
- *Claude AI-Assisted*

### pyproject.toml
- Moved the neko_devkit pin to v0.4.0.

### uv.lock
- Updated neko_devkit to v0.4.0.

### .github/workflows/changelog.yml
- Moved the neko_devkit pin to v0.4.0.

# Version - 1.2.0.dev2 - [9412510](https://github.com/k8thekat/a_sonarr_radarr/commit/9412510)
## Radarr searches, history, manual import and PyPI packaging
- *Claude AI-Assisted*

### a_sonarr_radarr/__init__.py
- Added `SonarrAPI.history()` for `GET history`.
	- It walks the pages up to a `limit`, and filters by event, series or download.
- Added `SonarrAPI.download_clients()` for `GET downloadclient`.
- Added `SonarrAPI.media_management()` for `GET config/mediamanagement`.
- Added `SonarrAPI.manual_import()` for `GET manualimport`.
- Added `SonarrAPI.import_files()` for the `ManualImport` command.
- Added `RadarrAPI.missing()`, which returns the missing movies.
- Added `RadarrAPI.releases()`, which searches for a movie by `movie_id`.
	- Both replaced an override that raised `NotImplementedError`.
- Added `manual_import()` and `import_files()` overrides to `RadarrAPI`.
	- Both raise `NotImplementedError`.
- Version bump to `1.2.0.dev2`.

### a_sonarr_radarr/modules.py
- Added the `DownloadClient`, `ManualImportItem`, `HistoryRecord` and `MediaManagement` classes.
- Added `tmdb_id`, `minimum_availability` and `is_available` to `Series`.
- Added `movie_titles`, `mapped_movie_id` and `edition` to `Release`.

### a_sonarr_radarr/_enums.py
- Added the `HistoryEvent` enum.
- Added `CommandName.manual_import`.

### a_sonarr_radarr/_types.py
- Added the keys a live Radarr 5.14 sends that had no type.
	- On a movie, a release, a history record, a queue record and the media management settings.
- Added `MovieFilePayload`, `MovieCollection`, `RatingSource` and `MissingMoviePage`.
- Changed `tvdbId` on `SeriesPayload` to `NotRequired`, a movie has none.
- Added `series`, `episode` and `movie` to `QueueRecordPayload`.

### pyproject.toml
- Changed `license` to the SPDX form with `license-files`.
	- The table form put the whole license text in the package metadata.
- Removed the license classifier, which the SPDX form replaces.
- Updated the `setuptools` floor to 77, the first version with the SPDX form.
- Added `py.typed` as package data.
- Added the changelog and issues links.

### .github/workflows/build.yml
- Added the wheel to the build, and a `twine check` of the built files.

### README.md
- Added a "History and manual import" sample.
- Added the missing movies and release search to the Radarr sample.

### TODO.md
- Removed the entries for the Radarr searches and the four typed endpoints.
- Added entries for the Radarr manual import, the `downloadIgnored` event and the first PyPI release.
- Added an entry for `Series` comparing equal across Radarr movies.

# Version - 1.2.0.dev1 - [c64e058](https://github.com/k8thekat/a_sonarr_radarr/commit/c64e058)
## Download client, manual import and history types
- *Claude AI-Assisted*

### a_sonarr_radarr/_types.py
- Added `DownloadClientPayload` for `GET downloadclient`.
- Added `ManualImportPayload` for `GET manualimport`.
- Added `ManualImportFile` for the body of a `ManualImport` command.
- Added `HistoryRecordPayload` and `HistoryPage` for `GET history`.
- Added `MediaManagementPayload` for `GET config/mediamanagement`.

### a_sonarr_radarr/__init__.py
- Version bump to `1.2.0.dev1`.

### TODO.md
- Added an entry for the four endpoints that are typed without a method.

## Settings, log and title parser methods
- *Claude AI-Assisted*

### a_sonarr_radarr/__init__.py
- Added `SonarrAPI.indexers()` for `GET indexer`.
- Added `SonarrAPI.release_profiles()` for `GET releaseprofile`.
- Added `SonarrAPI.custom_formats()` for `GET customformat`.
- Added `SonarrAPI.quality_definitions()` for `GET qualitydefinition`.
- Added `SonarrAPI.parse()` for `GET parse`.
- Added `SonarrAPI.logs()` for `GET log`.
	- It walks the pages up to a `limit`.
- Fixed `queue()` returning the first page only.
	- It walks the pages the way `missing()` does.
- Added `parse()` and `release_profiles()` overrides to `RadarrAPI`.
	- Both raise `NotImplementedError`.
- Version bump to `1.2.0.dev0`.
	- `version_info` moved to minor 2 with it.

### a_sonarr_radarr/modules.py
- Added the `Indexer`, `ReleaseProfile` and `CustomFormat` classes.
- Added the `QualityDefinition`, `ParseResult` and `LogRecord` classes.
- Added `to_settings()` for the rows of a settings form.
	- It leaves out a row marked as a secret.

### README.md
- Added a "Settings and the log" sample.
- Updated the queue call in the "Missing episodes" sample.

### TODO.md
- Removed the queue paging entry.
- Removed the entry for the six endpoints without methods.

## Missing episodes and release search
- *Claude AI-Assisted*

### a_sonarr_radarr/__init__.py
- Added `SonarrAPI.missing()` for `wanted/missing`.
- Added `SonarrAPI.releases()` for the release search.
	- It reads the search results and grabs no release.
- Added `SonarrAPI.delete_queue_item()` for `DELETE queue/{id}`.
	- Radarr takes the same call.
- Added `include_unknown` to `queue()`.
	- It returns the downloads Sonarr matched to no series.
- Added a per request `timeout` to `_request()`.
- Added `RELEASE_TIMEOUT` for the slower release search.
- Added `missing()` and `releases()` overrides to `RadarrAPI`.
	- Both raise `NotImplementedError` for now.
- Updated the version from `1.1.0-dev` to `1.1.0.dev1`.
- Fixed `version_info`, which still read 1.0.0.

### a_sonarr_radarr/_types.py
- Added `MissingPage`, `ReleasePayload` and `ReleaseRejection`.
- Added `series` to `EpisodePayload`.
- Added the keys a live Sonarr 4.0.20 sends that had no type.
	- Found with a key drift check on each endpoint.
- Added `QualityModel`, `QualityPayload` and `QualityRevision` for the `quality` key.
- Added `MediaInfoPayload`, `QualityProfileItem` and `QueueStatusMessage`.
- Added `ReleaseEpisodeInfo` and `SceneMapping`.
- Added `IndexerPayload`, `ProviderField` and `ProviderFieldOption`.
- Added `ReleaseProfilePayload`, `LogRecordPayload` and `LogPage`.
- Added `QualityDefinitionPayload`.
- Added `CustomFormatPayload` and `CustomFormatCondition`.
- Added `ParsePayload`, `ParsedEpisodeInfo` and `ParsedSeriesTitle`.
	- No method reads these six endpoints yet.
- Added `CustomFormatRef` for the `customFormats` key.
- Added `ProfileFormatItem` for the `formatItems` key.

### a_sonarr_radarr/advisories.py
- Updated the `UNCHECKED` layout to ruff's format.

### a_sonarr_radarr/modules.py
- Added the `Release` class.
- Added `Episode.series`.
- Added `episode_id` and `season_number` to `QueueRecord`.
- Added `download_id`, `added`, `output_path`, `episode_has_file` and `status_messages` to `QueueRecord`.
- Removed an unused `# type: ignore` from `Generic.__repr__`.

### README.md
- Added a "Missing episodes" sample.

### TODO.md
- Added the Radarr, queue paging and capture entries.
- Added the entry for the indexer, profile, size limit and log methods.

### pyproject.toml
- Updated the `neko_devkit` pin from `v0.1.0` to `v0.3.1`.

### uv.lock
- Updated the lock for `neko_devkit` `v0.3.1`.

### .github/workflows/changelog.yml
- Updated the `neko-changelog` pin from `v0.1.0` to `v0.3.1`.

## Changelog version header
- *Claude AI-Assisted*

### CHANGELOG.md
- Added the 1.1.0-dev version header for `neko-changelog`.
	- It won't start on a hand-written changelog without one.

## Moved onto neko_devkit
- *Claude AI-Assisted*

### local.py
- Replaced the copied helpers with the neko_devkit imports.
- Added `ArrLauncher` for the `-radarr` flag.
	- `-radarr` runs after the launcher and logs to the same handler.
- Renamed `ini_load` to `arr_ini_load`.
	- Avoids a clash with neko_devkit's `ini_load`.
- Moved the local paths to the `.` names.
- Removed the file-wide ignores and the unused imports.
- Added the GPL header as the module docstring.

### pyproject.toml
- Swapped `asqlite` for `neko-devkit`, pinned to v0.1.0.
- Ignored D103 in `local.py`.
- Updated pyright's log folder exclude.

### uv.lock
- Updated for the new dev dependency.

### .gitignore
- Changed the ignored names to the `.` prefix.

### .local.ini.sample
- Renamed from `local.ini.sample`.

### .github/workflows/changelog.yml
- Replaced with the neko_devkit workflow.

### .github/scripts/gen_changelog.py
- Removed, `neko-changelog` replaces it.

### .vscode/tasks.json
- Pointed the docstring tasks at `neko-docstring-attrs`.

### numpy_template/docstring_attrs.py
- Removed, `neko-docstring-attrs` replaces it.

### NOTES.md
- Updated the captures folder name.

## Changelog generator fixes


### .github/scripts/gen_changelog.py *w/Claude
- Version lookup also accepts the older `## Version -` header.
- Fixed the first line of every commit being dropped; `git log` was passed `'--format="%B"'`, and without a shell the quotes are literal.
	- Theme headers were lost and a `$` first line was never skipped once a release spanned more than one commit.
- Headers are one `#` deeper than the commit line and always spaced, so `# file.py` becomes `## file.py` and `## Sub` nests as `### Sub`.
- Branch check uses `git branch --show-current` instead of the first line of `git branch`, which is alphabetical.
- The branch error message reported the closed `changelog` file instead of the branch.

## Episode endpoints: add to Sonarr, reject on Radarr


### _types.py
- Added `EpisodePayload` and `EpisodeFilePayload` typed payloads for the /episode and /episodefile resources

### modules.py
- Added `Episode` and `EpisodeFile` models over the episode payloads

### __init__.py *w/Claude
- Added `episodes` and `get_episode` to `SonarrAPI` for the /episode endpoint
- Overrode both on `RadarrAPI` to raise `NotImplementedError`
	- Radarr has no episodes; the inherited calls would reach `GET /episode` and fail with a misleading 404 after a wasted round trip
- Named the two Sonarr-only methods in the `RadarrAPI` class docstring
- Normalised the class docstring's double-backtick identifiers to single backticks

## Turn the hub stream into the actions a consumer can act on


### signalr.py
- Unwrapped the nested message body; `action` and `resource` live under `body`, not at the top level, so every message was decoding as a bare `sync`.

### _types.py *w/Claude
- Split `SignalRMessageBody` out of `SignalRBody` to model that nesting; only `name` and `body` sit at the top level.
- Added `hasFile` to `SeriesPayload`. Radarr reports a movie's single file as a bool where Sonarr counts episode files.

### __init__.py *w/Claude
- `_on_event` now normalises the action before the subscribers see it. Sonarr and Radarr never send `created`, so keying a notification on it fired never.
	- A library `updated` for an id that is not cached yet is re-labelled `created`, which is the only reliable "added" signal the hub gives.
	- A file `updated` that raised the parent's file count is re-labelled `created` for a first import; one that did not stays `updated` for a quality upgrade.
	- `queue` and `health` only ever arrive as a body-less `sync`, so each is diffed against the last-seen set and every genuinely new record is re-emitted as its own `created`.
- Added `_dispatch`, `_apply_file`, `_library_file_count`, `_diff_queue` and `_diff_health`; `RadarrAPI` overrides the file count to read `has_file`, since `episode_file_count` is always 0 for a movie.
- `listen` warms the library first; without a baseline the first `updated` for every existing entry would look like a fresh add.
- The queue and health baselines seed on their first read after a connect, so nothing already downloading or already warned about is reported as new.
- `_request` lists its `Raises` exceptions bare, matching the rest of the file and what numpydoc specifies.

### modules.py *w/Claude
- Added `Series.has_file`, the movie-side file signal the import detection reads.

### sample.py *w/Claude
- `listen_sample` keys on the normalised actions and shows an add, a grab and a health warning.

### README.md
- Rewrote the Live updates section to document what each action now means, and why the raw hub cannot be keyed on directly.
- Reworked the feature list and examples into plain prose; no em dashes.

### NOTES.md
- Recorded the hub-action trap and how `_on_event` normalises it, confirmed against roughly 82k captured live events.
- Absorbed the captured-response index from `_responses/README.md` so contributors find it with the rest of the developer context.
- Dropped the stale `extensions/sonarr.py` pointers and the consumer-specific helper list.

### numpy_template/numpy.mustache
- Docstring parameter separator is now `name : type`.

### .vscode/settings.json
- Enabled `python.analysis.supportRestructuredText` so Pylance resolves the `:class:` roles.

### advisories.py
- Replaced em dashes in docstrings and comments with `-`.

### errors.py
- Replaced em dashes in docstrings and comments with `-`.

### _enums.py
- Replaced em dashes in docstrings with `-`.

### local.py
- Docstring parameter separator is now `name : type`.

# Version - 1.1.0-dev - [16a10ab](https://github.com/k8thekat/a_sonarr_radarr/commit/16a10ab)

# CHANGELOG

## SignalR generalised, backoff, template sync — v1.1.0-dev

# signalr.py
- Extracted `SignalRClient` base class from `SonarrSignalR` for the shared *arr SignalR transport
    - `_service_name` class variable drives task names, log lines and error messages
    - `__class__.__name__` → `type(self).__name__` in all log calls so subclass names resolve correctly
- Added `SonarrSignalR(SignalRClient)` and `RadarrSignalR(SignalRClient)` wrappers
    - Set `_service_name` to `"Sonarr"` / `"Radarr"` respectively
- Replaced manual `RECONNECT_BASE` constant with `ExponentialBackoff(base=2)`
    - Delays now include jitter instead of fixed doublings
    - Exponent auto-resets after a long stable connection (`base * 2^11` seconds)
    - `RECONNECT_CEILING` still caps the maximum delay at 120s

# __init__.py
- Added `_signalr_class` class attribute to `SonarrAPI` (`SonarrSignalR`) and `RadarrAPI` (`RadarrSignalR`)
- `listen()` now uses `self._signalr_class(...)` instead of hardcoded `SonarrSignalR(...)`
- `listener` attribute typed as `Optional[SignalRClient]` on the base, `Optional[RadarrSignalR]` in docs

# backoff.py
- Added `ExponentialBackoff` class (MIT, from Rapptz)
    - Generic over `Literal[True]`/`Literal[False]` to type-narrow `delay()` return

# local.py
- Synced with `Python_Template/local.py` structure
    - Added `Local` class with `request()`, `write_data_to_file()`, `load_data_from_file()`, `ini_load()`, `flatten()`, `time_validation()`, `type_builder()`
    - Added `SQLHandler` class for generic `asqlite` operations
    - Added `DumpParameters`, `WriteDataParametersPartial`, `WriteDataParameters` TypedDicts
    - `LogHandler` expanded with `sentry` placeholder, `code_formats`, `default_code_format`
- `subprocess.run` in `--upgrade` uses a list instead of a shell string
- `_parsed_args` uses explicit `Launcher()` namespace
- Constants renamed: `local_data_path` → `LOCAL_DATA_PATH`, `response_path` → `RESPONSE_PATH`

# .github/scripts/gen_changelog.py
- Version line parsing made robust: searches for the first `# Version -` line instead of assuming line 0
    - Falls back to `0.0.0` when no version header is found

# numpy_template/docstring_attrs.py
- New script: scans Python classes for attributes and inserts/updates NumPy-style Attributes sections
    - Supports `--write`, `--class`, `--line`, `--include-private` flags

# .vscode/tasks.json
- Added VSCode tasks for docstring attribute generation (write and preview)

# pyproject.toml
- Added ruff ignores: `RUF003`, `SLF001`, `TRY400`
- Added `asqlite` to dev dependency group

# .gitignore
- Added `*local_data/`

# TODO.md
- Removed stale items: branch/gen_changelog note, completed RadarrAPI task, outdated packaging note

## Post-rename cleanup and consistency pass

# sample.py
- Fixed imports from old `async_sonarr` package name to `a_sonarr_radarr`

# README.md
- Rewritten to reflect `a_sonarr_radarr` name and Radarr support
    - Added Radarr usage section with `RadarrAPI` example
    - Updated install line and all code examples
    - Credits both Sonarr and Radarr teams

# .github/scripts/gen_changelog.py
- Updated hardcoded project name and directory from `GarlandToolsAPI_wrapper`/`async_garlandtools` to `a_sonarr_radarr`
- Updated project branch from `development` to `main`

# a_sonarr_radarr/__init__.py
- Changed `__class__.__name__` to `type(self).__name__` in 8 log calls on inherited methods
    - `RadarrAPI` now logs as `RadarrAPI` instead of `SonarrAPI`

# a_sonarr_radarr/modules.py, errors.py, signalr.py, advisories.py
- Logger names changed from hardcoded `"sonarr.*"` to `__name__`
    - Now resolves to `a_sonarr_radarr.modules` etc. matching the actual package name

# ason_radrr/ → asr/
- Renamed shorthand alias package from `ason_radrr` to `asr`

# pyproject.toml
- Updated setuptools packages list from `ason_radrr` to `asr`

# .gitignore
- Added `*.egg-info/` and `_responses/`
- Removed stale `async_sonarr.egg-info/` from tracked files

## Renamed package from `async_sonarr` to `a_sonarr_radarr`

# a_sonarr_radarr/
- Renamed package directory from `async_sonarr` to `a_sonarr_radarr`
- Updated license headers in all modules
- Updated `__title__` and `__credits__` metadata

# ason_radrr/
- Created shorthand import alias package
    - `from ason_radrr import SonarrAPI, RadarrAPI` re-exports the full public surface

# pyproject.toml
- Project name, description, keywords, URL, setuptools packages and version attr updated
- `ason_radrr` added to setuptools packages list

# local.py
- Import changed from `async_sonarr` to `a_sonarr_radarr`

## `ResponseDataAlias` and `_ErrorBody` type aliases

# __init__.py
- Defined `ResponseDataAlias` inside `TYPE_CHECKING` as a `Union` of every response TypedDict
    - Documents the concrete return of `_request`; signature stays `Any` because pyright strict
      won't narrow a `Union | Any` to a specific TypedDict member without key checks
- Moved `_ErrorBody` alias into `TYPE_CHECKING` alongside `ErrorPayload` and `ValidationFailure`
    - `from __future__ import annotations` makes all annotations lazy, so TYPE_CHECKING-only
      names work in parameter annotations
- Removed the bare `Any` annotation from the local `body` variable in `_request`
- Removed the runtime import of `ErrorPayload` and `ValidationFailure` that the old
  module-level `_ErrorBody` assignment needed

## Typed error responses and tightened `_request` hints

# _types.py
- Added `ErrorPayload` TypedDict for non-validation error responses

# __init__.py
- `_error` body parameter typed as `list[ValidationFailure] | ErrorPayload | str | None`
    - `isinstance` checks now narrow to the real TypedDicts instead of `Unknown`
    - Removed the intermediate `failures` list comprehension; `body` passes directly after narrowing
- `json_body` parameter typed as `Optional[dict[str, Any]]` instead of `Optional[Any]`
- `ErrorPayload` and `ValidationFailure` kept in `TYPE_CHECKING` alongside the `_ErrorBody` alias

## RadarrAPI inheritance off SonarrAPI

# __init__.py
- Added `RadarrAPI(SonarrAPI)` subclass for the Radarr v3 API
    - Overrides 8 class-level attributes to swap resource paths, default port, hub messages and query params
    - `add_movie()`, `search_movie()`, `refresh_movie()` for movie-specific operations
    - `check_version()` skips Sonarr advisories since they don't apply to Radarr
- Added class-level configuration attributes to `SonarrAPI` so subclasses can override them
    - `_default_port`, `_library_resource`, `_queue_include_param`, `_queue_unknown_param`
    - `_delete_exclusion_param`, `_hub_library_message`, `_hub_file_message`, `_hub_file_id_key`
- Changed `_normalise` from `@staticmethod` to `@classmethod` to use `cls._default_port`
- Updated `library()`, `get_series()`, `lookup()`, `add_series()`, `delete_series()`, `queue()`, `_on_event()` to use class attributes instead of hardcoded values
- Added `DEFAULT_RADARR_PORT = 7878`
- Added `RadarrAPI` to `__all__`

# _enums.py
- Added Radarr command names to `CommandName`
    - `movies_search`, `refresh_movie`, `rescan_movie`, `missing_movies_search`
- Added Radarr hub messages to `SignalRMessage`
    - `movie`, `movie_file`

# local.py
- `ini_load()` now accepts a `section` parameter, defaults to `"SONARR"`
- Added `radarr_test()` function reading from `[RADARR]`
- Added `-radarr` launch arg

# local.ini.sample
- Added `[RADARR]` section with default port 7878
