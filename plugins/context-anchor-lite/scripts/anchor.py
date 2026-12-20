"""Small entry point invoked by Codex with Python isolated mode."""
import sys
from pathlib import Path


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from anchor_core import run_hook
    run_hook()


if __name__ == "__main__":
    main()
