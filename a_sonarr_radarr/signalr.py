"""Copyright (C) 2021-2026 Katelynn Cadwallader.

This file is part of a_sonarr_radarr.

a_sonarr_radarr is free software; you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation; either version 3, or (at your option)
any later version.

a_sonarr_radarr is distributed in the hope that it will be useful, but WITHOUT
ANY WARRANTY; without even the implied warranty of MERCHANTABILITY
or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public
License for more details.

You should have received a copy of the GNU General Public License
along with a_sonarr_radarr; see the file COPYING.  If not, write to the Free
Software Foundation, 51 Franklin Street - Fifth Floor, Boston, MA
02110-1301, USA.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
from typing import TYPE_CHECKING, Any, ClassVar, Optional

import aiohttp

from ._enums import SignalRAction, SignalRMessage, SignalRMessageType
from .backoff import ExponentialBackoff

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Iterator

    from ._types import SignalRBody, SignalRFrame, SignalRMessageBody, SignalRNegotiation

    SignalRCallback = Callable[[SignalRMessage, SignalRAction, dict[str, Any]], Awaitable[None]]

__all__ = ("RadarrSignalR", "SignalRClient", "SonarrSignalR")

LOGGER = logging.getLogger(__name__)

# SignalR frames a JSON payload by terminating it with an ASCII record separator rather than by
# length, so a single websocket message can carry several frames and must be split before decoding.
RECORD_SEPARATOR = "\x1e"

# The server drops a client it has not heard from inside its own `ClientTimeoutInterval`, 30s by
# default, so the keepalive has to be comfortably under half of that.
PING_INTERVAL: float = 12.0

# A restarted *arr instance refuses connections for a few seconds; a reverse proxy that is down can
# refuse them for a lot longer, hence a ceiling rather than a retry count.
RECONNECT_CEILING: float = 120.0


class SignalRClient:
    """A listener for an *arr application's ASP.NET Core SignalR hub.

    Both Sonarr and Radarr (and the wider *arr family) use the same SignalR protocol - negotiate
    over HTTP for a connection token, open the websocket with that token, send a JSON protocol
    handshake, then read ``receiveMessage`` invocations indefinitely. This base class handles all
    of that; subclasses (:class:`SonarrSignalR`, :class:`RadarrSignalR`) set :attr:`_service_name`
    so logs and error messages identify which instance is talking.

    .. warning::
        The API key is passed as ``access_token`` in the query string, because that is the only
        place the *arr frontend can put it and therefore the only place the hub reads it from.
        Anything logging these URLs verbatim would leak the key; :meth:`_safe_url` exists for
        that reason.

    Attributes
    ----------
    connected : :class:`bool`
        Whether the websocket is currently open and past its handshake.

    """

    # Subclasses override this so logs and error messages name the right service.
    _service_name: ClassVar[str] = "SignalR"

    def __init__(
        self,
        base_url: str,
        api_key: str,
        session: aiohttp.ClientSession,
        callback: SignalRCallback,
        *,
        url_base: str = "",
    ) -> None:
        """Build the listener. Nothing connects until :meth:`start` is called.

        Parameters
        ----------
        base_url : :class:`str`
            The instance root, eg ``http://localhost:8989``.
        api_key : :class:`str`
            The API key for the *arr instance.
        session : :class:`aiohttp.ClientSession`
            The session to negotiate and open the websocket on.
        callback : :class:`SignalRCallback`
            Awaited once per hub message, with the message name, the action and the raw resource.
        url_base : :class:`str`, optional
            The instance's own URL base setting, when it is served under a sub-path, by default ``""``.

        """
        self._base_url: str = base_url.rstrip("/")
        self._api_key: str = api_key
        self._session: aiohttp.ClientSession = session
        self._callback: SignalRCallback = callback
        self._url_base: str = f"/{url_base.strip('/')}" if url_base.strip("/") else ""

        self._task: Optional[asyncio.Task[None]] = None
        self._socket: Optional[aiohttp.ClientWebSocketResponse] = None
        self._connected: bool = False
        self._closing: bool = False

    @property
    def connected(self) -> bool:
        return self._connected

    @property
    def _hub_url(self) -> str:
        """Returns the hub path, honouring the instance's URL base setting."""
        return f"{self._base_url}{self._url_base}/signalr/messages"

    def _safe_url(self, url: str) -> str:
        """Returns a URL with the API key replaced, so it can go in a log line."""
        return url.replace(self._api_key, "<api_key>") if self._api_key else url

    async def start(self) -> None:
        """Open the connection and keep it open, reconnecting on its own until :meth:`stop` is called."""
        if self._task is not None and not self._task.done():
            return
        self._closing = False
        self._task = asyncio.create_task(self._run(), name=f"{self._service_name.lower()}-signalr")
        LOGGER.info("<%s.%s> | Listener started | Hub: %s", type(self).__name__, "start", self._safe_url(self._hub_url))

    async def stop(self) -> None:
        """Close the connection and stop reconnecting.

        Sets the closing flag before cancelling so the reconnect loop treats the cancellation as
        intended rather than as a dropped connection to back off from.
        """
        self._closing = True
        if self._socket is not None and not self._socket.closed:
            await self._socket.close()
        if self._task is not None and not self._task.done():
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
        self._task = None
        self._connected = False
        LOGGER.info("<%s.%s> | Listener stopped", type(self).__name__, "stop")

    async def _run(self) -> None:
        """The reconnect loop; one iteration is one connection's whole life.

        Uses :class:`ExponentialBackoff` to compute reconnect delays with jitter, capped at
        ``RECONNECT_CEILING``. The backoff exponent auto-resets after a stable connection (no
        ``delay()`` call for ``base * 2^11`` seconds), so a long-lived session that drops once
        starts its retry curve from the bottom.
        """
        backoff = ExponentialBackoff(base=2)
        attempt: int = 0
        while not self._closing:
            try:
                await self._connect()
                attempt = 0
            except asyncio.CancelledError:
                raise
            except Exception as error:  # noqa: BLE001 # a listener that dies on one bad frame is worse than one that retries
                attempt += 1
                LOGGER.warning(
                    "<%s.%s> | Connection failed | Attempt: %s | Error: %s",
                    type(self).__name__,
                    "_run",
                    attempt,
                    error,
                )
            finally:
                self._connected = False

            if self._closing:
                break
            delay: float = min(backoff.delay(), RECONNECT_CEILING)
            LOGGER.debug("<%s.%s> | Reconnecting | Delay: %.1fs", type(self).__name__, "_run", delay)
            await asyncio.sleep(delay)

    async def _negotiate(self) -> str:
        """Ask the hub for a connection token.

        Returns
        -------
        :class:`str`
            The ``connectionToken``, which the websocket URL wants as ``id``.

        Raises
        ------
        ConnectionError
            Negotiation was refused, or answered without a token.

        """
        url: str = f"{self._hub_url}/negotiate"
        params: dict[str, str] = {"access_token": self._api_key, "negotiateVersion": "1"}
        async with self._session.post(url=url, params=params) as response:
            if response.status != 200:
                msg = f"{self._service_name} refused the SignalR negotiation with a {response.status}."
                raise ConnectionError(msg)
            payload: SignalRNegotiation = await response.json()

        # `negotiateVersion: 0` servers answer with only `connectionId`, and it doubles as the token.
        token: Optional[str] = payload.get("connectionToken") or payload.get("connectionId")
        if not token:
            msg = f"The SignalR negotiation carried no connection token. | Error: {payload.get('error', 'none given')}"
            raise ConnectionError(msg)
        return token

    async def _connect(self) -> None:
        """Negotiate, open the websocket, handshake, then read until the socket closes."""
        token: str = await self._negotiate()
        params: dict[str, str] = {"access_token": self._api_key, "id": token}
        # `heartbeat` is aiohttp's own websocket ping, which keeps intermediaries from idling the
        # connection out; the SignalR ping below is a separate, application level keepalive.
        async with self._session.ws_connect(url=self._hub_url, params=params, heartbeat=30.0) as socket:
            self._socket = socket
            await self._handshake(socket=socket)
            self._connected = True
            LOGGER.info("<%s.%s> | Connected | Hub: %s", type(self).__name__, "_connect", self._safe_url(self._hub_url))

            keepalive: asyncio.Task[None] = asyncio.create_task(
                self._keepalive(socket=socket), name=f"{self._service_name.lower()}-signalr-ping"
            )
            try:
                await self._read(socket=socket)
            finally:
                keepalive.cancel()
                with contextlib.suppress(asyncio.CancelledError):
                    await keepalive
                self._socket = None
                self._connected = False

    async def _handshake(self, socket: aiohttp.ClientWebSocketResponse) -> None:
        """Send the protocol handshake and wait for the hub to accept it.

        Raises
        ------
        ConnectionError
            The hub answered the handshake with an error, or closed instead of answering.

        """
        await socket.send_str(json.dumps({"protocol": "json", "version": 1}) + RECORD_SEPARATOR)
        message: aiohttp.WSMessage = await socket.receive()
        if message.type is not aiohttp.WSMsgType.TEXT:
            msg = f"The SignalR handshake was answered with a {message.type.name} rather than a frame."
            raise ConnectionError(msg)

        # An accepted handshake is an empty object; a refused one carries `error`.
        for frame in self._frames(payload=message.data):
            error: Optional[str] = frame.get("error")
            if error:
                msg = f"{self._service_name} rejected the SignalR handshake. | Error: {error}"
                raise ConnectionError(msg)
            break

    async def _keepalive(self, socket: aiohttp.ClientWebSocketResponse) -> None:
        """Send a SignalR ping on an interval, so the hub does not time the connection out."""
        ping: str = json.dumps({"type": SignalRMessageType.ping.value}) + RECORD_SEPARATOR
        while not socket.closed:
            await asyncio.sleep(PING_INTERVAL)
            if socket.closed:
                return
            with contextlib.suppress(ConnectionResetError, aiohttp.ClientError):
                await socket.send_str(ping)

    async def _read(self, socket: aiohttp.ClientWebSocketResponse) -> None:
        """Read frames until the socket closes, dispatching each hub message to the callback."""
        async for message in socket:
            if message.type is aiohttp.WSMsgType.TEXT:
                for frame in self._frames(payload=message.data):
                    await self._dispatch(frame=frame)
            elif message.type in {aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.CLOSING, aiohttp.WSMsgType.ERROR}:
                LOGGER.debug("<%s.%s> | Socket closing | Type: %s", type(self).__name__, "_read", message.type.name)
                return

    @staticmethod
    def _frames(payload: str) -> Iterator[SignalRFrame]:
        """Split one websocket message into its frames and decode each.

        A single message can hold several frames, and a malformed one is skipped rather than taking the
        connection down with it.
        """
        for chunk in payload.split(RECORD_SEPARATOR):
            if not chunk:
                continue
            try:
                yield json.loads(chunk)
            except json.JSONDecodeError:
                LOGGER.warning("<%s.%s> | Undecodable frame | Chunk: %.120s", "SignalRClient", "_frames", chunk)

    async def _dispatch(self, frame: SignalRFrame) -> None:
        """Unwrap a ``receiveMessage`` invocation and hand it to the callback."""
        frame_type: int = frame.get("type", 0)
        if frame_type == SignalRMessageType.ping:
            return
        if frame_type == SignalRMessageType.close:
            LOGGER.info("<%s.%s> | Hub closed the connection | Error: %s", type(self).__name__, "_dispatch", frame.get("error"))
            return
        if frame_type != SignalRMessageType.invocation or frame.get("target") != "receiveMessage":
            return

        for body in frame.get("arguments", []):
            await self._handle(body=body)

    async def _handle(self, body: SignalRBody) -> None:
        """Coerce one hub message and await the callback, swallowing whatever the callback raises.

        The callback belongs to the consumer, so a bug in it must not close a connection the consumer
        is relying on staying open.
        """
        raw_name: str = body.get("name", "")
        try:
            name: SignalRMessage = SignalRMessage(raw_name)
        except ValueError:
            LOGGER.debug("<%s.%s> | Unhandled hub message | Name: %s", type(self).__name__, "_handle", raw_name)
            return

        # Sonarr nests the action and resource under `body`; only `name` sits at the top level.
        inner: SignalRMessageBody = body.get("body", {})
        try:
            action: SignalRAction = SignalRAction(inner.get("action", SignalRAction.sync.value))
        except ValueError:
            action = SignalRAction.sync

        try:
            await self._callback(name, action, inner.get("resource", {}))
        except asyncio.CancelledError:
            raise
        except Exception:
            LOGGER.exception("<%s.%s> | Callback raised | Name: %s | Action: %s", type(self).__name__, "_handle", name, action)


class SonarrSignalR(SignalRClient):
    """SignalR listener for a Sonarr instance."""

    _service_name: ClassVar[str] = "Sonarr"


class RadarrSignalR(SignalRClient):
    """SignalR listener for a Radarr instance."""

    _service_name: ClassVar[str] = "Radarr"
