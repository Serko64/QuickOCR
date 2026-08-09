; Inno Setup Skript fuer QuickOCR
;
; Voraussetzung: `pyinstaller packaging/quickocr.spec` wurde ausgefuehrt,
; sodass dist\QuickOCR\ existiert.
;
;   iscc packaging\windows\installer.iss
;
; Ergebnis: dist\QuickOCR-1.0.0-Setup.exe

#define AppName "QuickOCR"
#define AppVersion "1.0.0"
#define AppPublisher "QuickOCR"
#define AppExeName "QuickOCR.exe"

[Setup]
AppId={{8F3A6D21-4C7E-4B92-9E15-2A7D5C1B3E48}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
OutputDir=..\..\dist
OutputBaseFilename={#AppName}-{#AppVersion}-Setup
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
; Installation ins Benutzerprofil braucht keine Administratorrechte. Wer
; systemweit installieren will, waehlt das im Assistenten selbst.
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#AppExeName}
SetupIconFile=..\..\assets\icons\quickocr.ico
DisableProgramGroupPage=yes
LicenseFile=..\..\LICENSE

[Languages]
Name: "deutsch"; MessagesFile: "compiler:Languages\German.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "startupicon"; Description: "QuickOCR beim Anmelden starten"; GroupDescription: "Start"

[Files]
Source: "..\..\dist\QuickOCR\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{group}\{cm:UninstallProgram,{#AppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: startupicon

[Run]
Filename: "{app}\{#AppExeName}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Heruntergeladene OCR-Modelle liegen im Benutzer-Cache und wuerden sonst
; als verwaiste Daten zurueckbleiben.
Type: filesandordirs; Name: "{localappdata}\QuickOCR"

[Code]
function InitializeSetup(): Boolean;
var
  ResultCode: Integer;
begin
  // Eine noch laufende Instanz haelt die Programmdateien offen.
  Exec('taskkill.exe', '/F /IM {#AppExeName}', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  Result := True;
end;
