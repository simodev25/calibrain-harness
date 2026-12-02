# Strict fallback when the big-move forecast contributes nothing

The required big-move filter cannot compare the historical probability to itself plus a positive margin. Keep the existing comparison when a forecast contributes. If no available forecast has a positive weight, report the reason and allow strict signals only: the existing strict checks and the base-only EV of the proposed side must pass. Do not apply the Explore exception in this case. No changes to calibration, thresholds, or execution safety, and no deployment as part of this change.

Disabling the filter would allow exploratory trades with negative EV. Leaving the impossible comparison in place would block even strict signals that pass the existing quality checks and whose historical benchmark clears the EV threshold.
