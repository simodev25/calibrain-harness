# Confirmed trade-entry sound

Approved short design: the user accepted a brief beep for confirmed new bot
positions, a Sound ON/OFF control and Test button, with browser audio activation
by an initial click. No sound for signals, refused orders or historical positions.

## Approach and scope

Use Web Audio in the existing client, not a native OS notification/service.
This works while the application/window remains running and audio is permitted.
It does not promise sound with a closed app, a suspended browser or muted OS.
No dependency, downloaded audio, new model request or trading rule is needed.

## Confirmation event

The MT5 executor currently updates confirmed entries without emitting the
frontend's existing `trade` event. Emit an additive, structured `trade` message
only after a broker-confirmed owned position is persisted as open:

`{action:"opened", id, market_id, broker_ticket, symbol, side, opened_ts, confirmed_ts}`

- Cover normal protected-entry confirmation and live reconciliation of an
  uncertain entry created during this executor session.
- Do not emit from signals, sizing, rejected/uncertain submission, repeated
  synchronization of already-open rows, historical recovery after restart,
  closes or manual/unowned positions.
- Historical suppression uses the executor session start and row creation time;
  a previously persisted opening row can still be reconciled, silently.
- Notification failures must never mark a confirmed order uncertain, change
  trading settings, halt the executor or prevent reconciliation.
- Event delivery is best-effort; it is not an order journal or replay protocol.

## Client behavior

- Consume only live `trade` messages with `action:"opened"`, valid identifiers,
  the currently connected market/account and a recent confirmation timestamp.
- One beep per account/ticket in a window; duplicate messages/reconnects do not
  repeat it. Preserve a bounded seen-key list in sessionStorage across reloads.
- No beep for initial account/trade-history loading. Discard rather than queue
  notifications while muted, not activated or unavailable; activating later
  must not play old entries.
- A short, quiet synthesized tone (approximately 180 ms) needs no audio asset.
- Header Sound control explicitly activates/resumes browser audio through a
  user click. Provide mute and Test; Test only plays the sound, never a trade.
- Remember the sound preference locally. After reload, show activation-required
  honestly if browser audio is not unlocked; saved preference is not proof that
  playback is permitted. Unsupported/denied audio must not break live data/UI.
- Use existing English UI styling/labels. No global OS permission request.
- Multiple independent windows can each notify; cross-window leader election
  and closed-app OS notifications are outside this small feature.

## Safety and verification

Test confirmations with fake SDK/MCP only, and browser events using an isolated
WebSocket fixture. Verify oscillator scheduling and deduplication mechanically;
headless playback does not certify the user's speaker volume.
No deliberate live order or paid model request for testing.

Deployment may require a backend restart for the additive event and a frontend
build. Verify demo identity, current settings/Auto-trade, native protection and
no uncertain writes before relevant rollout. Preserve existing positions and
settings; do not use sound controls as trading controls. Keep commits local.
