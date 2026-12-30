"""Replay the published G11 run, even when other local runs exist."""
from pathlib import Path
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parents[1]
    reference = root / "runs/g11-rueckkehr-8qn6ppls"
    subprocess.run(
        [sys.executable, "-m", "genesis.recall_study", "--workers", "1",
         "--verify", str(reference)],
        cwd=root,
        check=True,
    )


if __name__ == "__main__":
    main()
