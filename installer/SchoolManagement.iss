; Version must match app/core/version.py
#define MyVersion "1.0.0"

[Setup]
; Never change AppId: it is how an update finds the old installation
AppId={{8F3B2C61-5D4A-4E9B-A7C2-1B6E9D0F4A35}
AppName=School Management System
AppVersion={#MyVersion}
DefaultDirName={autopf}\SchoolManagement
DefaultGroupName=School Management System
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=admin
AppMutex=SchoolManagementMutex
OutputDir=Output
OutputBaseFilename=SchoolManagement-Setup-{#MyVersion}
Compression=lzma2
SolidCompression=yes

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"

[InstallDelete]
; Removes old program files only, never school data
Type: filesandordirs; Name: "{app}\_internal"

[Dirs]
Name: "{commonappdata}\SchoolManagement"; Permissions: users-modify; Flags: uninsneveruninstall

[Files]
Source: "..\dist\SchoolManagement\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\School Management System"; Filename: "{app}\SchoolManagement.exe"
Name: "{autodesktop}\School Management System"; Filename: "{app}\SchoolManagement.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\SchoolManagement.exe"; Description: "Start now"; Flags: postinstall nowait skipifsilent