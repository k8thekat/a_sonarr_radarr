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
- 🗨 Radarr is the same API with movies in place of series — `SonarrAPI` would subclass cleanly once
  the shared request/cache parts are pulled into a base class.

**Packaging**
- Not on PyPI yet; `Kuma_Kuma` consumes it as an editable install.
- `dist/` and the release workflow are copied from `GarlandToolsAPI_wrapper` and have never run here.
- 🗨 `aiohttp_client_cache` is detected by duck typing rather than imported, so it stays out of
  `dependencies`. Revisit if a real cache integration is wanted.
