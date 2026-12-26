"""A chat platform's HTTP 429 keeps the wait its ``Retry-After`` named, through each adapter's real send path.

LINE, SMS (Twilio), WhatsApp Cloud and Mattermost dropped the header, so the shared retry used its 2 s / 4 s
backoff inside the platform's penalty, or resent the reply as plain text into it.
"""

import asyncio
from contextlib import asynccontextmanager
from types import SimpleNamespace

import httpx
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from gateway.config import PlatformConfig
from gateway.delivery_ledger import flood_wait_seconds, is_flood_error
from tests.gateway._plugin_adapter_loader import load_plugin_adapter

aiohttp = pytest.importorskip("aiohttp")
_SID = "ACtest"


def _line(monkeypatch, base, session):
    line = load_plugin_adapter("line")
    monkeypatch.setattr(line, "LINE_PUSH_URL", f"{base}/push")
    adapter = line.LineAdapter(PlatformConfig(enabled=True, extra={"channel_access_token": "t", "channel_secret": "s"}))
    adapter._client = line._LineClient("t")
    return adapter


def _sms(monkeypatch, base, session):
    sms = load_plugin_adapter("sms")
    monkeypatch.setattr(sms, "TWILIO_API_BASE", base)
    for name, value in {"TWILIO_ACCOUNT_SID": _SID, "TWILIO_AUTH_TOKEN": "t", "TWILIO_PHONE_NUMBER": "+15550001111"}.items():
        monkeypatch.setenv(name, value)
    adapter = sms.SmsAdapter(PlatformConfig(enabled=True, api_key="t"))
    adapter._http_session = session
    return adapter


def _whatsapp_cloud(monkeypatch, base, session):
    cloud = load_plugin_adapter("whatsapp_cloud")
    adapter = cloud.WhatsAppCloudAdapter(
        PlatformConfig(enabled=True, extra={"phone_number_id": "1", "access_token": "t"}))
    monkeypatch.setattr(adapter, "_graph_url", lambda path: f"{base}/{path}")
    adapter._http_client = session.httpx
    return adapter


def _mattermost(monkeypatch, base, session):
    mattermost = load_plugin_adapter("mattermost")
    adapter = mattermost.MattermostAdapter(PlatformConfig(enabled=True, token="t", extra={"url": base}))
    adapter._session = session
    return adapter


# Each platform's own 429 body, and a body every one of them reads as a delivered message.
PLATFORMS = {
    "line": (_line, {"message": "The API rate limit has been exceeded. Try again later."}),
    "sms": (_sms, {"code": 20429, "message": "Too Many Requests", "status": 429}),
    "whatsapp_cloud": (_whatsapp_cloud, {"error": {"code": 130429, "message": "(#130429) Rate limit hit"}}),
    "mattermost": (_mattermost, {"id": "api.context.rate_limit", "message": "limit exceeded"}),
}
_DELIVERED = {"id": "post1", "sid": "SM1", "messages": [{"id": "wamid.1"}]}


@asynccontextmanager
async def _platform(name, monkeypatch, headers):
    """The adapter against a server that refuses the first send with 429; yields it, the requests and the sleeps."""
    build, refusal = PLATFORMS[name]
    requests, slept, real_sleep = [], [], asyncio.sleep

    async def handle(request):
        requests.append(request.path)
        if len(requests) == 1:
            return web.json_response(refusal, status=429, headers=headers)
        return web.json_response(_DELIVERED)

    async def sleep(delay, *args):
        slept.append(delay)
        await real_sleep(0)

    app = web.Application()
    app.router.add_route("*", "/{tail:.*}", handle)
    async with TestServer(app) as server, aiohttp.ClientSession() as session, httpx.AsyncClient() as client:
        session_like = session if name != "whatsapp_cloud" else SimpleNamespace(httpx=client)
        adapter = build(monkeypatch, str(server.make_url("")).rstrip("/"), session_like)
        monkeypatch.setattr("gateway.platforms.base.asyncio.sleep", sleep)
        yield adapter, requests, slept


@pytest.mark.asyncio
@pytest.mark.parametrize("name", PLATFORMS)
async def test_the_retry_waits_as_long_as_the_platform_asked(name, monkeypatch):
    async with _platform(name, monkeypatch, {"Retry-After": "17"}) as (adapter, requests, slept):
        result = await adapter._send_with_retry("U123", "hello")
    assert result.success, result.error
    assert len(requests) == 2
    waits = [s for s in slept if s >= 1]
    assert len(waits) == 1 and 17 <= waits[0] <= 18  # plus the shared jitter


@pytest.mark.asyncio
@pytest.mark.parametrize("name", PLATFORMS)
async def test_a_long_wait_goes_to_the_delivery_ledger(name, monkeypatch):
    """Past the inline cap nothing is sent again now, and the ledger can read the platform's wait."""
    async with _platform(name, monkeypatch, {"Retry-After": "300"}) as (adapter, requests, slept):
        result = await adapter._send_with_retry("U123", "hello")
    assert not result.success and result.retry_after == 300
    assert len(requests) == 1 and not [s for s in slept if s >= 1]
    assert is_flood_error(result.error) and flood_wait_seconds(result.error) == 300


@pytest.mark.asyncio
@pytest.mark.parametrize("name", PLATFORMS)
async def test_a_429_without_a_wait_backs_off(name, monkeypatch):
    """No immediate plain-text resend: it is still a rate limit."""
    async with _platform(name, monkeypatch, {}) as (adapter, requests, slept):
        result = await adapter._send_with_retry("U123", "hello")
    assert result.success and len(requests) == 2
    assert [s for s in slept if s >= 1], "resent without waiting"
