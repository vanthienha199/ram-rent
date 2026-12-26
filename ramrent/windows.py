"""Windows: what every running program holds, asked with one PowerShell question. Read only, no admin rights.

  WorkingSetPrivate   memory in RAM that belongs to this program alone, the number Task Manager shows as Memory
  PrivatePageCount    all private memory it has reserved. The part that is not in RAM is squeezed, on the disk, or was
                      never touched. Windows does not say which, so this column is an upper limit
"""
import json

from .run import run

ASK = """$ErrorActionPreference='SilentlyContinue'
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$w=@{}; Get-CimInstance Win32_PerfFormattedData_PerfProc_Process | ForEach-Object { $w[[int]$_.IDProcess]=[long]$_.WorkingSetPrivate }
$p=Get-CimInstance Win32_Process | ForEach-Object { [pscustomobject]@{pid=[int]$_.ProcessId;parent=[int]$_.ParentProcessId;path=$_.ExecutablePath;name=$_.Name;line=$_.CommandLine;held=$w[[int]$_.ProcessId];all=[long]$_.PrivatePageCount} }
$c=Get-CimInstance Win32_ComputerSystem; $u=Get-CimInstance Win32_Processor | Select-Object -First 1
@{programs=@($p);ram=[long]$c.TotalPhysicalMemory;chip=$u.Name} | ConvertTo-Json -Depth 4 -Compress"""
_seen = None


def ask():
    global _seen
    if _seen is None:
        code, text, _ = run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", ASK], 90)
        try:
            _seen = json.loads(text) if code == 0 else {}
        except ValueError:
            _seen = {}
    return _seen


def parse(d):
    out = []
    for p in d.get("programs") or []:
        if not p.get("pid") or p.get("held") is None:
            continue
        held = max(0, int(p["held"]))
        out.append({"pid": p["pid"], "parent": p.get("parent") or 0, "user": 1000 if p.get("path") else 0, "held": held, "away": max(0, int(p.get("all") or 0) - held),
                    "path": p.get("path") or p.get("name") or "", "words": (p.get("line") or "").split()[:12], "boss": -1})
    return out


def programs():
    return parse(ask())


def machine():
    d = ask()
    return {"system": "Windows", "chip": (d.get("chip") or "").strip(), "ram": d.get("ram") or 0, "squeezed": None, "disk": None}
