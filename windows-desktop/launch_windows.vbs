Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
projDir = fso.GetParentFolderName(WScript.ScriptFullName)

' Start server hidden in background
WshShell.Run "pythonw """ & projDir & "\server.py"" --port 8095", 0, False
WScript.Sleep 900

url = "http://127.0.0.1:8095"

On Error Resume Next
Err.Clear
WshShell.Run "msedge --app=" & url & " --new-window", 1, False
If Err.Number <> 0 Then
    Err.Clear
    WshShell.Run "chrome --app=" & url & " --new-window", 1, False
End If
If Err.Number <> 0 Then
    Err.Clear
    WshShell.Run url, 1, False
End If
On Error GoTo 0
