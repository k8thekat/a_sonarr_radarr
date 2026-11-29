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
- `missing()` and `releases()` for Radarr. Radarr's `wanted/missing` returns movies and its release
  search takes a `movieId`.
- `queue()` reads the first page only. Walk the pages the way `missing()` does.
- Capture `wanted/missing` and `release` into `.responses/` from a live instance.
- `indexer`, `releaseprofile`, `customformat`, `qualitydefinition`, `parse` and `log` have payload
  types in `_types.py` and no methods yet.

**Packaging**
- Not on PyPI yet; `Kuma_Kuma` consumes it as an editable install.
- The release workflow has never run here.
- 🗨 `aiohttp_client_cache` is detected by duck typing rather than imported, so it stays out of
  `dependencies`. Revisit if a real cache integration is wanted.
