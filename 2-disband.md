## What does this PR do?

A group cannot be disbanded when one of its members was a profile that has since been deleted, if that member still had a deferred turn from before member homes were recorded. Every attempt is refused with `member_home_unknown`, and nothing the user can do clears it.

The refusal exists because Disband must not settle a turn that some agent might still run. When the member is off the roster and no home was recorded, the home is unknown, so the turn is kept. But if this host deleted the profile, that proof is available: the profile's delete tombstone is there, its home directory is gone, and no gateway owns that home.

This PR accepts exactly that combination as proof that nothing can run the turn, so Disband settles it. Anything less keeps the current refusal.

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

- `gateway/session_hosted_member_homes.py`: `_deleted_here` checks for the tombstone, the missing home and the absent gateway; `_home_unknown` no longer reports such a member as unknown.
- `tests/gateway/test_hosted_room_deleted_member_disband.py` (new):
  - a deleted member's turn is cancelled and the room disbands;
  - with the home removed but no tombstone, or a tombstone but the home still there, the turn is kept and the refusal is unchanged.

## How to Test

1. Run `just test tests/gateway/test_hosted_room_deleted_member_disband.py`. The disband test fails on `main` with `member_home_unknown`; the two cases that must keep refusing pass on both.
2. The neighbouring hosted-room disband and member tests pass: 28 passed together with the new file.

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
