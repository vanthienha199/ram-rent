"""Run the tools of the system safely: fixed argument lists, never a shell, always a time limit."""
import os
import subprocess

# A small, fixed environment, so settings of your shell cannot change the results.
ENV = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C", "LANG": "C"} if os.name != "nt" else None


def run(args, timeout=30):
    """Return (exit code, stdout, stderr). Code 127 means missing, 124 means it took too long."""
    try:
        p = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, env=ENV)
    except (FileNotFoundError, PermissionError):
        return 127, "", "not found: " + args[0]
    except subprocess.TimeoutExpired as e:
        return 124, (e.stdout or b"").decode("utf-8", "replace"), "timed out"
    return p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
