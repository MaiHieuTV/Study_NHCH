"""Run Worker -> Manager -> Supervisor -> Reporter."""
from pathlib import Path
import sys,json,subprocess

def run(cmd): subprocess.run([sys.executable,*cmd],check=True)
def main(root,subject,overwrite=False):
    run(['tools/agent_worker.py',root,subject]); run(['tools/agent_manager.py',root,subject,str(overwrite)]); run(['tools/agent_supervisor.py',root,subject]); run(['tools/agent_reporter.py',root,subject])
    # Rebuild public site data after agent processing.
    run(['tools/build_site_data.py',root])
if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else '.',sys.argv[2] if len(sys.argv)>2 else 'default',sys.argv[3].lower()=='true' if len(sys.argv)>3 else False)
