; Installer for Voice Cloning Studio. Built with Inno Setup 6:
;
;     ISCC.exe /DAppVersion=0.8.0 installer\voiceCloningStudio.iss
;
; It expects dist\VoiceCloningStudio\ to exist - the folder bundle built by
; voiceCloningStudio.spec. tools\buildInstaller.py builds (or reuses) that,
; self-tests it, and passes the version in from appConfig, so the installer,
; the About box and the package metadata cannot disagree.
;
; Per-user by design: installing needs no administrator rights and writes to
; the user's own Programs folder rather than C:\Program Files.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

#define AppName "Voice Cloning Studio"
#define Publisher "Charette AI Group, LLC"
#define RepoUrl "https://github.com/Charette-AI-Group/voiceCloningStudio"
#define ExeName "VoiceCloningStudio.exe"
#define BundleDir "..\dist\VoiceCloningStudio"

[Setup]
; Fixed for the life of the application: this is what lets an upgrade replace
; an install rather than sit beside it, and what the uninstaller is found by.
; Never regenerate it.
AppId={{8E4C7A2B-9F13-4D6E-B2A1-7C5E9D3F1A48}
AppName={#AppName}
AppVersion={#AppVersion}
VersionInfoVersion={#AppVersion}
AppPublisher={#Publisher}
AppPublisherURL={#RepoUrl}
AppSupportURL={#RepoUrl}/issues
AppUpdatesURL={#RepoUrl}/releases
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
SetupIconFile=..\src\voiceCloningStudio\resources\voiceCloningStudio.ico
UninstallDisplayIcon={app}\{#ExeName}
UninstallDisplayName={#AppName}
OutputDir=..\dist
OutputBaseFilename=VoiceCloningStudioSetup-{#AppVersion}
Compression=lzma2/normal
SolidCompression=yes
WizardStyle=modern
; Per-user, so there is no UAC prompt and no Program Files. With
; PrivilegesRequired=lowest, {autopf} resolves to the user's own programs
; folder rather than C:\Program Files.
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; Shown on the first page, so the licence is read before anything is written.
LicenseFile=..\LICENSE

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Dirs]
; Create the Documents\Voice Cloning Studio layout at install time too
; (the app also creates them on first start). Never remove user data on uninstall.
Name: "{userdocs}\{#AppName}"; Flags: uninsneveruninstall
Name: "{userdocs}\{#AppName}\voices"; Flags: uninsneveruninstall
Name: "{userdocs}\{#AppName}\working"; Flags: uninsneveruninstall
Name: "{userdocs}\{#AppName}\Generated Voices"; Flags: uninsneveruninstall
Name: "{userdocs}\{#AppName}\Models"; Flags: uninsneveruninstall
Name: "{userdocs}\{#AppName}\App Data"; Flags: uninsneveruninstall

[Files]
Source: "{#BundleDir}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#ExeName}"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#ExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#ExeName}"; Description: "{cm:LaunchProgram,{#StringChange(AppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; The bundle only. Saved voices, generated audio, models, settings, and logs
; in Documents\Voice Cloning Studio are kept.
Type: filesandordirs; Name: "{app}\_internal"

[Code]
{ A running copy holds its own files open, so replacing them mid-upgrade
  fails. Ask first, in words that name the application.

  SuppressibleMsgBox, not MsgBox: a plain MsgBox still appears under
  /SUPPRESSMSGBOXES and would hang a silent install. Silently, the answer is
  No - abort cleanly rather than fail halfway on a file in use. }
function InitializeSetup(): Boolean;
var
  WindowHandle: HWND;
begin
  Result := True;
  WindowHandle := FindWindowByWindowName('Voice Cloning Studio');
  if WindowHandle <> 0 then
    Result := SuppressibleMsgBox(
      '{#AppName} appears to be running.' + #13#10#13#10 +
      'Close it before continuing, or setup cannot replace its files.' + #13#10#13#10 +
      'Continue anyway?',
      mbConfirmation, MB_YESNO, IDNO) = IDYES;
end;
