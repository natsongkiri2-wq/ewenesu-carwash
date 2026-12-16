"""Run every test_*.py in this folder and print a summary. Exit code 1 if any fail."""
import glob, os, subprocess, sys
here = os.path.dirname(os.path.abspath(__file__))
failed = []
for f in sorted(glob.glob(os.path.join(here, 'test_*.py'))):
    name = os.path.basename(f)
    r = subprocess.run([sys.executable, f], capture_output=True, text=True, timeout=600)
    out = r.stdout
    passed = 'ALL PASS' in out and 'SOME FAIL' not in out and 'FAIL ' not in out and r.returncode == 0
    print(('PASS  ' if passed else 'FAIL  ') + name)
    if not passed:
        failed.append(name)
        print('\n'.join('      ' + l for l in (out + r.stderr).splitlines() if 'FAIL' in l or 'Error' in l or 'Traceback' in l)[:3000])
print()
print('ALL TESTS PASSED' if not failed else f'{len(failed)} FAILED: ' + ', '.join(failed))
sys.exit(1 if failed else 0)
