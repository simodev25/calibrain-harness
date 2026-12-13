import subprocess
import sys


def test_cli_exposes_reproducible_backfill_and_campaign_commands():
    result = subprocess.run([sys.executable, "-m", "ctb.cross_asset", "--help"], capture_output=True, text=True)
    assert result.returncode == 0
    assert "backfill" in result.stdout and "campaign" in result.stdout
