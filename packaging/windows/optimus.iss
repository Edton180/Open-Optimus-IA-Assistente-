; Instalador do Optimus para Windows 10 e 11 (Inno Setup 6).
;   iscc /DVersao=0.2.0 /DFonte=C:\caminho\da\fonte packaging\windows\optimus.iss
; Copia o código do Optimus e roda o scripts\instalar.ps1 (Python, ambiente, vozes, Ollama,
; atalhos). Não precisa de administrador: instala para o usuário atual.
#ifndef Versao
  #define Versao "0.0.0"
#endif
#ifndef Fonte
  #define Fonte "..\.."
#endif

[Setup]
AppId={{6B1F3C1E-6C1B-4A5E-9F3E-0F0A7A4C2B11}
AppName=Open Optimus
AppVersion={#Versao}
AppPublisher=Edton Braz
AppPublisherURL=https://github.com/Edton180/Open-Optimus-IA-Assistente-
DefaultDirName={localappdata}\Optimus\fonte
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir={#Fonte}\dist
OutputBaseFilename=Optimus-{#Versao}-Windows
SetupIconFile={#Fonte}\optimus\web\static\optimus.ico
UninstallDisplayIcon={app}\optimus\web\static\optimus.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
LicenseFile={#Fonte}\LICENSE

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "semia"; Description: "Não instalar a IA local agora (Ollama e modelo)"; Flags: unchecked

[Files]
Source: "{#Fonte}\*"; DestDir: "{app}"; Excludes: ".git\*,dist\*,tests\*,docs\imagens\*,docs\proposta\*,node_modules\*,*.pyc,__pycache__"; Flags: recursesubdirs ignoreversion

[Run]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\instalar.ps1"""; StatusMsg: "Preparando o Optimus (Python, vozes e IA). Pode levar alguns minutos..."; Tasks: not semia; Flags: waituntilterminated
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\instalar.ps1"" -SemIA"; StatusMsg: "Preparando o Optimus (Python e vozes)..."; Tasks: semia; Flags: waituntilterminated
Filename: "{localappdata}\Optimus\venv\Scripts\pythonw.exe"; Parameters: "-m optimus gui"; Description: "Abrir o Optimus agora"; Flags: postinstall nowait skipifsilent

[UninstallRun]
Filename: "{localappdata}\Optimus\venv\Scripts\optimus.exe"; Parameters: "startup remove"; Flags: runhidden; RunOnceId: "TirarInicializacao"

[UninstallDelete]
Type: filesandordirs; Name: "{localappdata}\Optimus\venv"
Type: files; Name: "{userdesktop}\Optimus.lnk"
Type: files; Name: "{userappdata}\Microsoft\Windows\Start Menu\Programs\Optimus.lnk"
