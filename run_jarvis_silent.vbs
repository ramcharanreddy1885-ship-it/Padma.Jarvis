Option Explicit

Dim shell, fileSystem, scriptPath, scriptFolder, logPath, command

Set shell = CreateObject("WScript.Shell")
Set fileSystem = CreateObject("Scripting.FileSystemObject")

scriptPath = fileSystem.BuildPath(fileSystem.GetParentFolderName(WScript.ScriptFullName), "jarvis_brain.py")
scriptFolder = fileSystem.GetParentFolderName(scriptPath)
logPath = fileSystem.BuildPath(shell.ExpandEnvironmentStrings("%TEMP%"), "jarvis.log")

shell.CurrentDirectory = scriptFolder
command = "cmd /c py -3.14 -u """ & scriptPath & """ >> """ & logPath & """ 2>&1"
shell.Run command, 0, False