"""Launch the setup only after the installed executable has exited."""
import os
import subprocess
import sys
import ctypes
from pathlib import Path

MUTEX_NAME = 'UniversalMediaDownloader.rpanayi.running'

def create_mutex():
    if os.name!='nt':return None
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.CreateMutexW.argtypes=[ctypes.c_void_p,ctypes.c_bool,ctypes.c_wchar_p]
    k.CreateMutexW.restype=ctypes.c_void_p
    h=k.CreateMutexW(None,False,MUTEX_NAME)
    return h

def restart_env(environ=None):
    env=dict(os.environ if environ is None else environ)
    for k in list(env):
        if k.startswith('_PYI_') or k=='_MEIPASS2':
            env.pop(k,None)
    env['PYINSTALLER_RESET_ENVIRONMENT']='1'
    return env

def powershell_script():
    # Environment variables carry literal paths rather than interpolating PowerShell source.
    return """$ErrorActionPreference='Stop'
$deadline=(Get-Date).AddSeconds(90)
do {
  $running=@(Get-Process -Name YouTubeDownloader -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $env:UMD_APP_PATH -or -not $_.Path })
  if ($running.Count -eq 0) { break }
  Start-Sleep -Milliseconds 400
} while ((Get-Date) -lt $deadline)
if ($running.Count -ne 0) {
  Add-Type -AssemblyName System.Windows.Forms
  [void][System.Windows.Forms.MessageBox]::Show('Close all Universal Media Downloader windows, then run the downloaded Setup manually.','Update')
  exit 1
}
Start-Process -FilePath $env:UMD_SETUP_PATH
"""

def launch_installer(path,flags=0):
    env=restart_env()
    env['UMD_APP_PATH']=str(Path(sys.executable).resolve())
    env['UMD_SETUP_PATH']=str(Path(path).resolve())
    # PyInstaller modifies Windows DLL search path; reset it for external processes.
    if os.name=='nt':ctypes.windll.kernel32.SetDllDirectoryW(None)
    try:
        return subprocess.Popen(['powershell.exe','-NoProfile','-NonInteractive','-Command',powershell_script()],env=env,creationflags=flags)
    finally:
        if os.name=='nt' and getattr(sys,'frozen',False):
            ctypes.windll.kernel32.SetDllDirectoryW(str(sys._MEIPASS))
