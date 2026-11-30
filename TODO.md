# TODO

**Testing**
- ⚠️ Untested against a live instance. Every check so far is against a mock Sonarr; the first real run
  wants `connect()` confirmed and the hub seen to subscribe.
- No test suite yet. `sample.py` is the only exercise of the public surface.

**API surface**
- Episode level endpoints (season/episode search, per-season monitoring) are modelled in `CommandName`
  but not exposed as methods.
- The hub carries `queue` messages, so a queue cache with the same invalidation as the library is
  possible; only `series` is applied in place today.
- Capture `wanted/missing` and `release` into `.responses/` from a live instance.
- `manual_import()`, `import_files()` and `parse()` for Radarr. Radarr matches a file or a title to a
  movie, and its `ManualImport` command takes a `movieId`.
- The `downloadIgnored` history event. No instance has sent it, so its filter number is unconfirmed.
- ⚠️ `Series.__eq__` and `Series.__hash__` compare on `tvdb_id` alone. A Radarr movie has no TVDB ID, so
  each movie compares equal to the next and a `set()` of movies collapses to a single movie.
  `Series.tmdb_id` is there to compare on as well.

**Packaging**
- Not on PyPI yet; `Kuma_Kuma` consumes it as an editable install.
- The name `a_sonarr_radarr` is free on PyPI.
- The sdist and the wheel build and pass `twine check` locally. The release workflow has never run here.
- The first release needs a trusted publisher set up on PyPI for `build.yml` and the `release` environment.
- ⚠️ PyPI already has a project named `asr`, and that project installs an `asr` package too. With the
  two installed together one `asr` overwrites the other, so the short alias needs a decision before a release.
- 🗨 `aiohttp_client_cache` is detected by duck typing rather than imported, so it stays out of
  `dependencies`. Revisit if a real cache integration is wanted.
