## What does this PR do?

After a voice turn, the first rate limit on the main model ends the turn with a `TypeError` instead of being handled as a rate limit:

```
unsupported operand type(s) for +: 'NoneType' and 'int'
```

The voice route saves a list of agent fields before it switches models and puts them back afterwards. It saved a field the agent did not have yet as `None`, then restored that `None`. `_rate_limit_backoff_count` only exists once a rate limit or a route change has set it, and its readers use `getattr(agent, "_rate_limit_backoff_count", 0)`. After the restore the attribute exists with the value `None`, so the default no longer applies.

The fix marks a missing field as missing when it is saved, and removes it again on restore. Fields that were set are restored as before.

## Related Issue

No existing issue found.

## Type of Change

- [x] 🐛 Bug fix (non-breaking change that fixes an issue)
- [ ] ✨ New feature (non-breaking change that adds functionality)
- [ ] 🔒 Security fix (undisclosed vulnerabilities in [SECURITY.md](https://github.com/NousResearch/hermes-agent/blob/main/SECURITY.md) §3.1 scope go to [Security Advisories](https://github.com/NousResearch/hermes-agent/security/advisories/new) first, not a public PR)
- [ ] 📝 Documentation update
- [ ] ✅ Tests (adding or improving test coverage)
- [ ] ♻️ Refactor (no behavior change)
- [ ] 🎯 New skill (bundled or hub)

## Changes Made

- `agent/voice_turn_route.py`: `_capture` records an absent field with a sentinel; `_reinstall` deletes such a field instead of setting it to `None`.
- `tests/agent/test_rate_limit_after_voice_turn.py` (new):
  - a typed turn, a voice turn, then a 429 from the main model, through a real `AIAgent` and a local fake provider: the turn is reported as a rate limit and the count is 1;
  - every field the voice route saves comes back as it was, set or absent.

## How to Test

1. Run `just test tests/agent/test_rate_limit_after_voice_turn.py`. Both tests fail on `main` and pass here.
2. The neighbouring voice, route and rate-limit tests in `tests/agent/` pass: 125 passed.

## Checklist

### Code

- [x] I've read the [Contributing Guide](https://github.com/NousResearch/hermes-agent/blob/main/CONTRIBUTING.md)
- [x] My commit messages follow [Conventional Commits](https://www.conventionalcommits.org/) (`fix(scope):`, `feat(scope):`, etc.)
- [x] I searched for [existing PRs](https://github.com/NousResearch/hermes-agent/pulls) to make sure this isn't a duplicate
- [x] My PR contains **only** changes related to this fix/feature (no unrelated commits)
- [x] I've run `just test` on the tests for the code I changed, and they pass (through `scripts/run_tests.sh`)
- [x] `just check` passes (the blocking lint and code-health checks CI runs)
- [x] I've added tests for my changes
- [x] I've tested on my platform: macOS 26 (Apple silicon), Python 3.14.9

### Documentation & Housekeeping

- [x] I've updated relevant documentation (README, `docs/`, docstrings) — or N/A
- [x] I've updated `cli-config.yaml.example` if I added/changed config keys — or N/A
- [x] I've updated `CONTRIBUTING.md` or `AGENTS.md` if I changed architecture or workflows — or N/A
- [x] I've considered cross-platform impact (Windows, macOS) per the [compatibility guide](https://github.com/NousResearch/hermes-agent/blob/main/CONTRIBUTING.md#cross-platform-compatibility) — or N/A
- [x] I've updated tool descriptions/schemas if I changed tool behavior — or N/A

This PR was prepared with AI assistance (Claude Code). The tests were run locally before submission.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
