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
[Files]
Source: "..\dist\YouTubeDownloader.exe"; DestDir: "{app}"; Flags: ignoreversion
[Icons]
Name: "{userdesktop}\YouTube Downloader"; Filename: "{app}\YouTubeDownloader.exe"
Name: "{userprograms}\YouTube Downloader"; Filename: "{app}\YouTubeDownloader.exe"
[Run]
Filename: "{app}\YouTubeDownloader.exe"; Parameters: "--repair"; StatusMsg: "Downloading dependencies..."; Flags: waituntilterminated
Filename: "{app}\YouTubeDownloader.exe"; Description: "Launch YouTube Downloader"; Flags: postinstall nowait skipifsilent
[UninstallDelete]
Type: filesandordirs; Name: "{app}\bin"
