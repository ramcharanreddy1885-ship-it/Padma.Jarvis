Option Explicit

Dim shell, fileSystem, projectFolder, launcher, startupFolder, shortcutPath
Dim shortcut

Set shell = CreateObject("WScript.Shell")
Set fileSystem = CreateObject("Scripting.FileSystemObject")

projectFolder = fileSystem.GetParentFolderName(WScript.ScriptFullName)
launcher = fileSystem.BuildPath(projectFolder, "run_jarvis_silent.vbs")
If Not fileSystem.FileExists(launcher) Then
    WScript.Echo "Jarvis launcher not found: " & launcher
    WScript.Quit 1
End If

startupFolder = shell.SpecialFolders("Startup")
shortcutPath = fileSystem.BuildPath(startupFolder, "Jarvis.lnk")
Set shortcut = shell.CreateShortcut(shortcutPath)
shortcut.TargetPath = shell.ExpandEnvironmentStrings( _
    "%WINDIR%\System32\wscript.exe")
shortcut.Arguments = """" & launcher & """"
shortcut.WorkingDirectory = projectFolder
shortcut.Description = "Start Jarvis after Windows sign-in"
shortcut.Save

WScript.Echo "Jarvis will start after Windows sign-in: " & shortcutPath
