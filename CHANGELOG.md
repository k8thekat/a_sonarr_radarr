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
