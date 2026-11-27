' Abre o Cortador Play sem janela de terminal e mostra o erro, se houver
Set sh = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
pasta = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = pasta
logArq = pasta & "\cortador_log.txt"

py = ""
For Each c In Array("python", "py")
    If py = "" Then
        If sh.Run("cmd /c where " & c & " >nul 2>&1", 0, True) = 0 Then py = c
    End If
Next
If py = "" Then
    MsgBox "Nao encontrei o Python neste computador." & vbCrLf & _
           "Rode o INSTALAR.bat e me mande um print.", 16, "Cortador Play"
    WScript.Quit
End If

codigo = sh.Run("cmd /c " & py & " -u """ & pasta & "\app_cortador.py"" > """ & logArq & """ 2>&1", 0, True)

If codigo <> 0 Then
    texto = ""
    If fso.FileExists(logArq) Then
        Set f = fso.OpenTextFile(logArq, 1)
        If Not f.AtEndOfStream Then texto = f.ReadAll
        f.Close
    End If
    MsgBox "O Cortador fechou com erro (codigo " & codigo & "):" & vbCrLf & vbCrLf & _
           Right(texto, 1200), 16, "Cortador Play"
End If
