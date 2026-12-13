"""Read-only arithmetic bound for a prospective cohort; never a power or market verdict."""
from __future__ import annotations

HOLDOUT_CAP_DAYS = 93


def cohort_budget(*, required_blocks: int, step_seconds: int, block_bars: int,
                  decisions_per_block: int) -> dict:
    values=(required_blocks,step_seconds,block_bars,decisions_per_block)
    if any(type(v) is not int or not 1<=v<=10**6 for v in values) or decisions_per_block>block_bars:
        raise ValueError("Positive integer block and decision counts are required")
    block_seconds=step_seconds*block_bars
    minimum=block_seconds*required_blocks
    cap=HOLDOUT_CAP_DAYS*86_400
    return {"minimum_seconds":minimum,"nominal_decisions_full_occupancy":required_blocks*decisions_per_block,
            "maximum_clock_blocks":cap//block_seconds,"holdout_cap_days":HOLDOUT_CAP_DAYS,
            "fits_calendar_cap":minimum<=cap,"power_qualified":False,
            "status":"CLOCK_CAP_ONLY" if minimum<=cap else "EXCEEDS_HOLDOUT_CAP"}


def main():
    import argparse
    import json

    p=argparse.ArgumentParser(description=__doc__)
    for name in ("required-blocks","step-seconds","block-bars","decisions-per-block"):
        p.add_argument("--"+name,type=int,required=True)
    try:
        result=cohort_budget(**vars(p.parse_args()))
    except ValueError as exc:
        p.error(str(exc))
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=="__main__": main()
