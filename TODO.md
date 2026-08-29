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
- ⭐ **DONE** `RadarrAPI(SonarrAPI)` — inherits shared request/cache/SignalR scaffolding; class-level
  attributes swap the resource path, default port, hub messages and query params. Movie-specific
  methods: `add_movie`, `search_movie`, `refresh_movie`. INI section: `[RADARR]`.

**Packaging**
- Not on PyPI yet; `Kuma_Kuma` consumes it as an editable install.
- `gen_changelog.py` was adapted from `GarlandToolsAPI_wrapper` but the release workflow has never run here.
- 🗨 `aiohttp_client_cache` is detected by duck typing rather than imported, so it stays out of
  `dependencies`. Revisit if a real cache integration is wanted.
