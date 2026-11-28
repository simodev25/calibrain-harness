# Confirmed trade-entry sound — verification

## Delivered

Header controls: **Sound OFF / Sound ON**, **Activate sound** after reload,
**Test**, and honest unavailable/retry states. A user click enables Web Audio.
Test is local audio only; no settings/trading endpoint is called.

A quiet ~180 ms / 880 Hz synthesized tone follows a live owned MT5 bot entry
confirmation. The additive `trade/action=opened` event is emitted after SQLite
confirmation, before the following account sync. Live uncertain-entry recovery
can notify once; historical restart recovery and already-open rows cannot.
Emitter failure does not change execution certainty or clear safety guards.

The client checks action, account, identifiers, side, timestamps and freshness,
then deduplicates account/ticket keys in bounded per-tab session storage. Muted
or locked events are consumed, never queued. Preference persists locally, but
reload still requires explicit activation. Suspension/mute disconnect active
tones, preventing delayed stale playback. Python timestamps are compared for
future time at the browser's millisecond precision.

## Automated evidence

- Baseline: **422 Python / 45 frontend** tests passed.
- Backend RED: 4 missing-confirmation-event failures; the 2 guard/silence cases
  already passed. All 6 notification regressions now pass.
- Frontend RED: 20 tests failed for the missing sound module/behavior.
- Whole-engine HTTP → fake model → stdio fake MT5 MCP → real bridge/executor →
  SQLite → actual WebSocket proof: notification assertion timed out with the
  notifier disabled, then passed with the real notifier. Sync/close cannot
  repeat the notification. No terminal or user database is contacted.
- Fresh-context independent review found the suspended-tone replay defect and
  malformed array-side acceptance. Both were verified with failing tests and
  fixed in one pass; the latter was regraded Important because it could consume
  the key before a subsequent valid confirmation.
- Browser investigation also exposed sub-millisecond false future rejection;
  a deterministic regression failed before precision normalization.
- Final **69 frontend / 428 Python / 1 desktop** tests passed.
- TypeScript no-emit and production static export passed. Build retained only
  the pre-existing Rosetta/x86 Node performance warning.
- No deferred review findings. Independent review scope was product commits
  `93ecb73..e0584fc`; fixes/E2E assertions were verified by the author with
  RED→GREEN and full suites, without a second review.

## Browser proof

Chromium checked the real built interface at **1600×1000** and **390×844**.
Isolated WebSocket routes injected entry events without forwarding them to the
backend. Real Web Audio nodes were instrumented, not replaced with fake tones.

Verified:

- initial positions/history silent;
- activation and Test via real clicks; oscillator scheduled while running,
  with a 180 ms end;
- one tone for a fresh confirmed entry, none for repeated tickets;
- silent refused/closed/signals, foreign account, stale/future/malformed events;
- mute discards events instead of queuing them;
- reconnect does not replay; reload restores preference as activation-required
  and retains seen-ticket keys;
- native AudioContext suspension disconnects old nodes before resume;
- denied audio shows Retry and disables Test; storage failures are harmless;
- mobile controls fit without page overflow;
- deployed real WebSocket remains connected, history stays silent, and Test
  plays locally without any mutation request.

No browser mutation requests or JavaScript errors. Full settings and editable
configuration matched before/after browser checks.
**Headless scheduling does not establish human audibility or speaker volume.**

## Deployment and preservation

Verified the connected OANDA TMS account remained **demo**, hedging, connected,
and executable, with no executor/sync error, pending opening intent or uncertain
close write. Four owned positions retained native SL/TP. Existing overdue
Forex exits were still broker-stale/market-closed refusals, not uncertain writes;
their deadlines, protections and normal reconciliation were not changed.

Gracefully restarted verified backend **9400 → 63778** to load the new event.
Startup follows the existing observe-only safeguard. After identity, settings,
positions and protections matched, restored the actual pre-restart Auto-trade
setting **ON** through the existing guarded `/api/trading` endpoint. This was
the only intentional deployment setting mutation, not a test entry.

The harness background launcher terminated that first replacement after its
120-second runtime limit. A first detached relaunch resolved the virtualenv
symlink to system Python and exited immediately with missing `aiohttp`; no
application/broker session started in that failed attempt. Corrected the
launcher to retain the absolute project-virtualenv path and detach from the
bounded harness job. Final persistent backend is **65416**. Repeated all
demo/settings/position checks and restored the same Auto-trade **ON** through
the guarded endpoint after that successful startup.

Compared the full public settings, all editable config values, four native
positions (tickets, symbols, sides, sizes, entries, SL/TP, ownership), and active
database rows (status, deadlines, SL/TP, close state): unchanged.
No forced live fill, paid model request or broker write was used for proof.
Existing automated trading continues under the user's unchanged settings.

## Review ownership decisions and limitations

- Deployment/preservation were verified by the author, not independently
  certified by the reviewer; residual operational review risk remains.
- Human audibility is deliberately left to the user's Test click; muted
  speakers/OS output cannot be detected by these tests.
- Closed-app notifications and cross-window leader election remain outside the
  approved feature; closing the app is silent, separate windows may each beep.
- Task 3 E2E assertions were outside the review snapshot; the author verified
  their negative control and the full passing suite, without independent review
  of those additional assertions.

Ignored local evidence: `data/trade-entry-sound-20261128/` contains
`browser-check.py`, `browser.json`, `sound-1600.png`, `sound-390.png`,
`send-diagnostics.json`, `preflight.json`, `before-restart.json`,
`after-restart.json`, and `runtime.log`.
No push or merge.
