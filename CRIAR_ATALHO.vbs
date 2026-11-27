' Cria o atalho "Cortador Play" na Area de Trabalho
Set sh = CreateObject("WScript.Shell")
pasta = CreateObject("Scripting.FileSystemObject").GetParentFolderName(WScript.ScriptFullName)
Set fso = CreateObject("Scripting.FileSystemObject")
antigo = sh.SpecialFolders("Desktop") & "\Cortador Jhow Play.lnk"
If fso.FileExists(antigo) Then fso.DeleteFile antigo
Set atalho = sh.CreateShortcut(sh.SpecialFolders("Desktop") & "\Cortador Play.lnk")
atalho.TargetPath = sh.ExpandEnvironmentStrings("%SystemRoot%") & "\System32\wscript.exe"
atalho.Arguments = """" & pasta & "\Cortador.vbs"""
atalho.WorkingDirectory = pasta
atalho.IconLocation = pasta & "\icone.ico,0"
atalho.Description = "Cortador Play - cortes para Shorts, TikTok e Reels"
atalho.Save
MsgBox "Pronto! O atalho 'Cortador Play' foi criado na Area de Trabalho.", 64, "Cortador Play"
