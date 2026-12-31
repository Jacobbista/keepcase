; Makes the installer, with Inno Setup 6: ISCC /DVersion=0.6 [/DFolder=path of the unpacked program] installer\keepcase.iss
; Result: dist\Keepcase-<version>-setup.exe

#ifndef Version
  #error Give the version: /DVersion=0.6
#endif
#ifndef Folder
  #define Folder "..\app\.cache\Keepcase"
#endif

[Setup]
; never change the AppId: Windows knows an installed Keepcase by it
AppId={{C231285B-9B44-42FF-85C1-F0A300B11D7C}
AppName=Keepcase
AppVersion={#Version}
AppVerName=Keepcase {#Version}
AppPublisher=jacobbista
AppPublisherURL=https://github.com/Jacobbista/keepcase
VersionInfoVersion={#Version}
; for this person only: no administrator is asked for, and the program can update itself
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\Keepcase
DisableDirPage=yes
DisableProgramGroupPage=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
LicenseFile=..\LICENSE
SetupIconFile=..\app\assets\icon.ico
UninstallDisplayIcon={app}\Keepcase.exe
ChangesAssociations=yes
WizardStyle=modern
Compression=lzma2/max
SolidCompression=yes
OutputDir=..\dist
OutputBaseFilename=Keepcase-{#Version}-setup

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"
Name: "it"; MessagesFile: "compiler:Languages\Italian.isl"
Name: "es"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "fr"; MessagesFile: "compiler:Languages\French.isl"
Name: "de"; MessagesFile: "compiler:Languages\German.isl"
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[InstallDelete]
; files an older version had and this one has not
Type: filesandordirs; Name: "{app}\app"
Type: filesandordirs; Name: "{app}\app.new"
Type: filesandordirs; Name: "{app}\app.old"
Type: filesandordirs; Name: "{app}\app.part"

[Files]
Source: "{#Folder}\*"; DestDir: "{app}"; Excludes: "__pycache__"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{autoprograms}\Keepcase"; Filename: "{app}\Keepcase.exe"
Name: "{autodesktop}\Keepcase"; Filename: "{app}\Keepcase.exe"; Tasks: desktopicon

[Registry]
; "Open with Keepcase" for disc images. Only an offer: what opens them by default stays as it is.
Root: HKCU; Subkey: "Software\Classes\Applications\Keepcase.exe"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "Keepcase"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Applications\Keepcase.exe\SupportedTypes"; ValueType: string; ValueName: ".iso"; ValueData: ""
Root: HKCU; Subkey: "Software\Classes\Applications\Keepcase.exe\shell\open\command"; ValueType: string; ValueData: """{app}\Keepcase.exe"" ""%1"""
Root: HKCU; Subkey: "Software\Classes\Keepcase.iso"; ValueType: string; ValueData: "Blu-ray disc image"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\Keepcase.iso\DefaultIcon"; ValueType: string; ValueData: "{app}\Keepcase.exe,0"
Root: HKCU; Subkey: "Software\Classes\Keepcase.iso\shell\open"; ValueType: string; ValueName: "FriendlyAppName"; ValueData: "Keepcase"
Root: HKCU; Subkey: "Software\Classes\Keepcase.iso\shell\open\command"; ValueType: string; ValueData: """{app}\Keepcase.exe"" ""%1"""
Root: HKCU; Subkey: "Software\Classes\.iso"; Flags: uninsdeletekeyifempty
Root: HKCU; Subkey: "Software\Classes\.iso\OpenWithProgids"; ValueType: string; ValueName: "Keepcase.iso"; ValueData: ""; Flags: uninsdeletevalue uninsdeletekeyifempty

[Run]
Filename: "{app}\Keepcase.exe"; Description: "{cm:LaunchProgram,Keepcase}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; the program replaces its own "app" folder when it updates, so these files are not the ones installed here.
; The saved projects, in {localappdata}\Keepcase, are the person's and stay.
Type: filesandordirs; Name: "{app}\app"
Type: filesandordirs; Name: "{app}\app.new"
Type: filesandordirs; Name: "{app}\app.old"
Type: filesandordirs; Name: "{app}\app.part"
Type: dirifempty; Name: "{app}"
