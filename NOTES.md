# CHANGELOG | COMMIT Message Structure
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
