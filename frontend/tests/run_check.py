"""Run one check and always save its command, output, and result."""
import datetime
from pathlib import Path
import subprocess
import sys

name, description, *command = sys.argv[1:]
started = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=3, minutes=30)))
try:
    result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    code = result.returncode
    output = result.stdout.decode('utf-8', errors='replace')
except OSError as error:
    code = 127
    output = str(error)
output = '\n'.join(line.rstrip() for line in output.replace('\r\n', '\n').splitlines()).rstrip()
report = Path('test-reports')
report.mkdir(exist_ok=True)
file = report / f'{started:%Y%m%d-%H%M%S}-{name}.md'
file.write_text(
    f'# {name}\n\n{description}\n\n'
    f'- Time (Asia/Tehran): {started.isoformat()}\n'
    f'- Command: `{" ".join(command)}`\n'
    f'- Result: {"PASS" if code == 0 else "FAIL"}\n'
    f'- Exit code: {code}\n\n'
    f'```text\n{output}\n```\n', encoding='utf-8')
print(output.encode(sys.stdout.encoding or 'utf-8', errors='replace').decode(sys.stdout.encoding or 'utf-8'))
print(f'Report: {file}')
sys.exit(code)
