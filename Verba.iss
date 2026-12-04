#define MyAppName "Verba"
#define MyAppVersion "1.1.0"
#define MyAppPublisher "Anton Kharchenko"
#define MyAppURL "https://github.com/KharAnton/Verba"
#define MyAppExeName "Verba.exe"

[Setup]
AppId={{A6F3C2E1-5B4D-4E8A-9C7F-2D1E0B3A4C5D}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={autopf}\{#MyAppName}
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\{#MyAppExeName}
OutputDir=installer
OutputBaseFilename=VerbaSetup
SetupIconFile=verba.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "ukrainian"; MessagesFile: "compiler:Languages\Ukrainian.isl"

[CustomMessages]
english.AdditionalOptions=Additional options:
ukrainian.AdditionalOptions=Додаткові параметри:
english.AutoStart=Start {#MyAppName} automatically when Windows starts
ukrainian.AutoStart=Запускати {#MyAppName} автоматично при старті Windows

[Tasks]
Name: "startup"; Description: "{cm:AutoStart}"; GroupDescription: "{cm:AdditionalOptions}"
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalOptions}"; Flags: unchecked

[Files]
Source: "dist\Verba\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "{#MyAppName}"; ValueData: """{app}\{#MyAppExeName}"""; Tasks: startup
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueName: "{#MyAppName}"; Flags: deletevalue; Tasks: not startup; Check: RunsInstalledVerba

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent

[Code]
const
  StartupKey = 'Software\Microsoft\Windows\CurrentVersion\Run';

procedure InitializeWizard;
begin
  if not WizardSilent and FileExists(AddBackslash(WizardDirValue) + '{#MyAppExeName}') then
    if RegValueExists(HKCU, StartupKey, '{#MyAppName}') then
      WizardSelectTasks('startup')
    else
      WizardSelectTasks('!startup');
end;

function RunsInstalledVerba: Boolean;
var
  Command: String;
begin
  Result := RegQueryStringValue(HKCU, StartupKey, '{#MyAppName}', Command) and
    SameText(RemoveQuotes(Command), ExpandConstant('{app}\{#MyAppExeName}'));
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
begin
  if (Step = usUninstall) and RunsInstalledVerba then
    RegDeleteValue(HKCU, StartupKey, '{#MyAppName}');
end;
