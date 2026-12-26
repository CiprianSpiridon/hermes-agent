# Improvements to offer to Hermes Agent

Checked against `main` on 2026-12-26 (`e690392011`).

## Ready: fix, tests and text done

Each has its own branch in this fork. The title and description are in this folder. They wait for a free pull request slot: with five of mine already open, GitHub refused a sixth.

| Branch | What it fixes |
|---|---|
| `fix/voice-route-restores-absent-fields` | The first rate limit after a voice turn ends in a `TypeError` |
| `fix/disband-deleted-member-profile` | A group with a deleted member can never be disbanded |
| `fix/config-read-during-secret-scope-import` | A config read fails while another thread is importing `agent.secret_scope` |
| `fix/adapter-429-retry-after` | LINE, SMS, WhatsApp Cloud and Mattermost drop the wait a 429 asked for |

## Someone else's pull request already covers it: help there

| Topic | Pull request | What I can add |
|---|---|---|
| Plugins keep running after their profile is removed | #129836 | Tests for a turn that outlived its Stop, and for plugins in a host process (commented) |
| Retry limit on a new board card | #89590 | A test that the card really stops at its limit (commented) |
| Duplicate container when a bot's screen re-attaches | #141636 | Where the files moved, and the existing test that must change (commented) |
| A chat reopened mid-turn shows the same steps twice | #127282 | It passes both of my full resume cases. Not commented yet |
| Matrix access tokens that expire | #94096, #140876 | Nothing yet |

## To check first: not proven on current `main`

- LINE: an image over 1 MB is sent as its own preview. Confirm LINE's limit, then reproduce.
- SQLite preflight: a sidecar file deleted between two checks can be reported as read-only. The window is very small, so probably not worth a pull request alone.
- Group chats: reaching a room by an older name after its root was renamed.
- Shared browser screen: the screen being closed as idle while a person is still using it.

## Before opening one

1. Search open and merged pull requests again, by symptom and by function name.
2. Rebase onto `main`, then run `just test <paths>` and `just check`.
3. One fix per pull request, with a test that fails on `main`.
