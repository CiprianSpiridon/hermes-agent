"""A rate limit on the main route after a voice turn counts its backoff instead of ending in a TypeError.

``_rate_limit_backoff_count`` exists only once a rate limit or a route change set it, and its readers use
``getattr(agent, "_rate_limit_backoff_count", 0)``. The voice route captured the missing field as None and restored
that None, so the next 429 raised ``unsupported operand type(s) for +: 'NoneType' and 'int'``.
"""

from __future__ import annotations

from types import SimpleNamespace

from agent import route_binding, voice_turn_route
from run_agent import AIAgent
from tests.fakes.fake_llm_provider import Error, FakeLLMServer, Text, write_hermes_home


def test_a_429_after_a_voice_turn_is_reported_as_a_rate_limit(tmp_path, monkeypatch):
    with FakeLLMServer([Text("typed answer"), Error(status=429, message="model is busy", retry_after=2)]) as main, \
            FakeLLMServer([Text("spoken answer")]) as voice:
        home = write_hermes_home(tmp_path / ".hermes", main.base_url, extra_config=(
            "auxiliary:\n  voice_chat:\n    provider: custom\n"
            f"    base_url: {voice.base_url}\n    model: voice-model\n    api_key: sk-fake-voice\n"
            "custom_providers:\n  - name: voice\n"
            f"    base_url: {voice.base_url}\n    models:\n      voice-model:\n        context_length: 128000\n"))
        monkeypatch.setenv("HERMES_HOME", str(home))
        agent = AIAgent(model="fake-model", provider="custom", base_url=main.base_url, api_key="sk-fake",
                        quiet_mode=True, skip_context_files=True, skip_memory=True, enabled_toolsets=["memory"])
        typed = agent.run_conversation("typed question")
        agent._voice_turn_pending = True
        spoken = agent.run_conversation("spoken question", conversation_history=typed["messages"])
        assert [r["model"] for r in voice.main_requests()] == ["voice-model"]

        busy = agent.run_conversation("typed again", conversation_history=spoken["messages"])

    assert busy["failed"] is True
    assert "429" in str(busy["error"])
    assert agent._rate_limit_backoff_count == 1
    assert agent.model == "fake-model"


def test_the_voice_route_restores_what_was_set_and_removes_what_was_not(monkeypatch):
    monkeypatch.setattr(route_binding, "reinstall_runtime_snapshot", lambda *_a, **_k: None)
    monkeypatch.setattr("agent.primary_runtime_snapshot._build_primary_runtime_snapshot", lambda *_a, **_k: {})
    agent = SimpleNamespace(_fallback_index=0, _fallback_activated=False, _credential_pool=None,
                            api_mode="chat_completions")
    before = {name: getattr(agent, name) for name in voice_turn_route._EXTRA_FIELDS if hasattr(agent, name)}

    state = voice_turn_route._capture(agent)
    for name in voice_turn_route._EXTRA_FIELDS:
        setattr(agent, name, "voice")
    voice_turn_route._reinstall(agent, state)

    after = {name: getattr(agent, name) for name in voice_turn_route._EXTRA_FIELDS if hasattr(agent, name)}
    assert after == before
