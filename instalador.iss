; Instalador do Cortador Play (Inno Setup 6)
[Setup]
AppName=Cortador Play
AppVersion=1.5
AppPublisher=Jhow Play
AppPublisherURL=https://www.youtube.com/@jhowplayoficial
DefaultDirName={localappdata}\Programs\CortadorPlay
DefaultGroupName=Cortador Play
PrivilegesRequired=lowest
OutputDir=Instalador
OutputBaseFilename=Instalar_CortadorPlay
SetupIconFile=icone.ico
UninstallDisplayIcon={app}\CortadorPlay.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=force

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na Área de Trabalho"; Flags: checkedonce

[Files]
Source: "dist\CortadorPlay\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\Cortador Play"; Filename: "{app}\CortadorPlay.exe"
Name: "{group}\Desinstalar Cortador Play"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Cortador Play"; Filename: "{app}\CortadorPlay.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\CortadorPlay.exe"; Description: "Abrir o Cortador Play"; Flags: nowait postinstall skipifsilent

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var R: Integer;
begin
  { fecha o Cortador Play (e cortes em andamento) antes de atualizar }
  Exec(ExpandConstant('{sys}\taskkill.exe'), '/F /T /IM CortadorPlay.exe', '', SW_HIDE, ewWaitUntilTerminated, R);
  Sleep(800);
  Result := '';
end;
