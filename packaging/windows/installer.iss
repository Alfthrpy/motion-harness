; Installs per user, without administrator rights: the app writes its videos and settings next to itself.
#ifndef Version
  #define Version "0.0.0"
#endif
[Setup]
AppId={{6E0C4B5E-3F0C-4C43-9E0B-5B7B7E5B6C11}
AppName=Panggung
AppVersion={#Version}
AppPublisher=Alfthrpy
AppPublisherURL=https://github.com/Alfthrpy/motion-harness
DefaultDirName={localappdata}\Programs\Panggung
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir=..\..\dist
OutputBaseFilename=Panggung-Setup-{#Version}
SetupIconFile=panggung.ico
UninstallDisplayIcon={app}\Panggung.exe
Compression=lzma2/normal
SolidCompression=yes
LZMANumBlockThreads=4
WizardStyle=modern

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktop"; Description: "Pintasan di desktop"

[InstallDelete]
; code from the previous version; what the owner made has other names and stays
Type: filesandordirs; Name: "{app}\runtime"
Type: filesandordirs; Name: "{app}\node_modules"
Type: filesandordirs; Name: "{app}\stage"
Type: filesandordirs; Name: "{app}\app"
Type: filesandordirs; Name: "{app}\engine"

[Files]
Source: "..\..\dist\Panggung\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion; Excludes: "\assets\catalog.json"
; the owner's own sorting: never replaced by an update
Source: "..\..\dist\Panggung\assets\catalog.json"; DestDir: "{app}\assets"; Flags: onlyifdoesntexist uninsneveruninstall

[Icons]
Name: "{userprograms}\Panggung"; Filename: "{app}\Panggung.exe"
Name: "{userdesktop}\Panggung"; Filename: "{app}\Panggung.exe"; Tasks: desktop

[Run]
Filename: "{app}\Panggung.exe"; Description: "Buka Panggung"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; videos, worlds, settings, and everything else the owner made are left in place
Type: filesandordirs; Name: "{app}\models"
Type: filesandordirs; Name: "{app}\out"
Type: filesandordirs; Name: "{app}\runtime"
Type: filesandordirs; Name: "{app}\stage"
