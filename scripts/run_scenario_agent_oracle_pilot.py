"""PowerShell-friendly Python launcher; does not change execution policy or authorization."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from scenario_agent.oracle_pilot.cli import main

if __name__=='__main__':raise SystemExit(main())
