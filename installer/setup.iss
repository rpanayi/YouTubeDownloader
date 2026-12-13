#define AppVersion GetEnv('APP_VERSION')
[Setup]
AppId=YouTubeDownloader.rpanayi
AppName=YouTube Downloader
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
[Files]
Source: "..\dist\YouTubeDownloader.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{userdesktop}\YouTube Downloader"; Filename: "{app}\YouTubeDownloader.exe"
Name: "{userprograms}\YouTube Downloader"; Filename: "{app}\YouTubeDownloader.exe"; AppUserModelID: "YouTubeDownloader.rpanayi"
[Run]
Filename: "{app}\YouTubeDownloader.exe"; Description: "Launch YouTube Downloader"; Flags: postinstall nowait skipifsilent
[UninstallDelete]
Type: filesandordirs; Name: "{app}\bin"

[Code]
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
