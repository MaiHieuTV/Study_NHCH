"""Orchestrator: Worker -> Manager -> Supervisor -> Reporter."""
import subprocess,sys
from pathlib import Path
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
for name in ('worker.py','manager.py','supervisor.py','reporter.py'):
    subprocess.run([sys.executable,str(ROOT/'tools'/'agents'/name),str(ROOT)],check=True)
