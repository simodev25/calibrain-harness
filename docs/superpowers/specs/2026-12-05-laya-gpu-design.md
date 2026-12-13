# Laya GPU backtests

Use the Mac's Apple GPU (PyTorch MPS) for new Laya backtests on the demo installation. Keep the pinned checkpoint, full decision state, all seven questions, policy, and execution simulation. The simulator still measures the model's actual response time for each decision.

Use full precision and compare outputs and speed against CPU on frozen inputs before rollout. Do not truncate inputs or substitute the older bracket-only adapter to gain speed. Keep CPU as the portable configuration and for previously frozen CPU runs. Pin the device at preview and include it in call metadata; a GPU run must not silently fall back to CPU or Jev.

Activate only the local demo release after the user's active run stops. Do not relaunch the full run, change Auto-trade or the live model, or alter existing runs.
