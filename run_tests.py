import subprocess

r = subprocess.run(['pytest', 'tests/', '--tb=short'], capture_output=True, text=True)
with open('test_results.txt', 'w', encoding='utf-8') as f:
    f.write(r.stdout)
    f.write("\nSTDERR:\n")
    f.write(r.stderr)
