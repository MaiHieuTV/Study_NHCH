"""Run Worker -> Manager -> Supervisor -> Reporter with error handling."""
from pathlib import Path
import sys, json, subprocess, traceback
from datetime import datetime, timezone, timedelta

def run(cmd, label=''):
    try:
        subprocess.run([sys.executable, *cmd], check=True)
    except subprocess.CalledProcessError as e:
        print(f'AGENT ERROR [{label}]: exit code {e.returncode}', file=sys.stderr)
        raise

def write_error_report(root, subject, error_msg):
    """Write a minimal failure report so web can show something."""
    tz = timezone(timedelta(hours=7))
    stamp = datetime.now(tz).strftime('%Y-%m-%d %I:%M:%S %p (UTC+7)')
    report = {
        'timestamp': stamp,
        'subject': subject,
        'status': 'failed',
        'error': error_msg,
        'log': f'{stamp} - [Agent FAILED {subject}: {error_msg}]'
    }
    out = Path(root) / 'assets' / 'agent-report.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')

def main(root, subject, overwrite=False):
    root = Path(root)
    try:
        run(['tools/agent_worker.py', str(root), subject], 'Worker')
        run(['tools/agent_manager.py', str(root), subject, str(overwrite)], 'Manager')
        run(['tools/agent_supervisor.py', str(root), subject], 'Supervisor')
        run(['tools/agent_reporter.py', str(root), subject], 'Reporter')
        # Rebuild public site data after agent processing.
        run(['tools/build_site_data.py', str(root)], 'BuildSiteData')
    except Exception as e:
        tb = traceback.format_exc()
        print(tb, file=sys.stderr)
        write_error_report(root, subject, str(e))
        sys.exit(1)

if __name__ == '__main__':
    main(
        sys.argv[1] if len(sys.argv) > 1 else '.',
        sys.argv[2] if len(sys.argv) > 2 else 'default',
        sys.argv[3].lower() == 'true' if len(sys.argv) > 3 else False
    )
