## What does this PR do?

A config read can fail while another thread is importing `agent.secret_scope` for the first time:

```
AttributeError: partially initialized module 'agent.secret_scope' ... has no attribute 'override_scope_read'
```

`hermes_cli/config_env_refs.py` looks the module up with `sys.modules.get("agent.secret_scope")`, so that reading config never loads it. But `sys.modules` lists a module from the start of its import, before its body has run. A read on a second thread at that moment gets the half-built module.

The fix keeps the "only if already loaded" rule, and gets the module through `importlib.import_module` when it is listed. The import system then waits for the other thread to finish. A process that never loads the module still does not load it.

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

- `hermes_cli/config_env_refs.py`: `_loaded_secret_scope()`, used by `_env_ref_lookup` and `one_override_scope_per_read`.
- `tests/hermes_cli/test_config_read_during_secret_scope_import.py` (new): holds the module's import open in a fresh interpreter, reads config on a second thread, and checks that the read waits and returns the right value. It covers `load_config` and a `${VAR}` lookup.

## How to Test

1. Run `just test tests/hermes_cli/test_config_read_during_secret_scope_import.py`. Both cases fail on `main` and pass here.
2. The neighbouring config and secret-scope tests pass: 621 passed, 14 skipped.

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
