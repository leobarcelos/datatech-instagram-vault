Option Explicit
Dim shell, fso, base, pythonw, cmd
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
base = fso.GetParentFolderName(WScript.ScriptFullName)
pythonw = fso.BuildPath(base, ".venv\Scripts\pythonw.exe")
If Not fso.FileExists(pythonw) Then
    MsgBox "DTIV Python environment was not found. Run install_dtiv.ps1 or setup_windows.ps1 first.", vbCritical, "DataTech Instagram Vault"
    WScript.Quit 1
End If
shell.CurrentDirectory = base
cmd = Chr(34) & pythonw & Chr(34) & " -m dtiv.main"
shell.Run cmd, 0, False
