#define AppVersion GetEnv('APP_VERSION')
[Setup]
AppId=YouTubeDownloader.rpanayi
AppName=Universal Media Downloader
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\YouTubeDownloader
PrivilegesRequired=lowest
OutputDir=..\release
OutputBaseFilename=YouTubeDownloader_Setup
Compression=lzma2
SetupIconFile=..\src\app.ico
AppPublisher=Rafael Panayi
CloseApplications=yes
RestartApplications=no
AppMutex=UniversalMediaDownloader.rpanayi.running
[Files]
Source: "..\dist\YouTubeDownloader.exe"; DestDir: "{app}"; Flags: ignoreversion
[InstallDelete]
Type: files; Name: "{userdesktop}\YouTube Downloader.lnk"
Type: files; Name: "{userprograms}\YouTube Downloader.lnk"
[Icons]
Name: "{userdesktop}\Universal Media Downloader"; Filename: "{app}\YouTubeDownloader.exe"
Name: "{userprograms}\Universal Media Downloader"; Filename: "{app}\YouTubeDownloader.exe"; AppUserModelID: "YouTubeDownloader.rpanayi"
[Run]
Filename: "{app}\YouTubeDownloader.exe"; Description: "Launch Universal Media Downloader"; Flags: postinstall nowait skipifsilent
[UninstallDelete]
Type: filesandordirs; Name: "{app}\bin"

[Code]
function SetEnv(Name, Value: String): Boolean;
  external 'SetEnvironmentVariableW@kernel32.dll stdcall';
function InitializeSetup(): Boolean;
begin
  Result := SetEnv('PYINSTALLER_RESET_ENVIRONMENT', '1');
  if not Result then
    MsgBox('Unable to prepare a clean application environment. Please restart Setup.', mbError, MB_OK);
end;

procedure CurStepChanged(CurStep: TSetupStep);
var ResultCode: Integer;
begin
  if CurStep = ssPostInstall then begin
    WizardForm.StatusLabel.Caption := 'Downloading dependencies (see progress window)...';
    if not Exec(ExpandConstant('{app}\YouTubeDownloader.exe'), '--repair', '', SW_SHOW, ewWaitUntilTerminated, ResultCode) then
      MsgBox('Could not start dependency installation. Use Repair in the application.', mbError, MB_OK)
    else if ResultCode <> 0 then
      MsgBox('Dependency installation failed. Use Repair in the application.', mbError, MB_OK);
  end;
end;
