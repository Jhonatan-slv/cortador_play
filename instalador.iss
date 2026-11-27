; Instalador do Cortador Play (Inno Setup 6)
[Setup]
AppName=Cortador Play
AppVersion=1.4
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
