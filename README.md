# Universal Media Downloader — v3.0.0

Windows 10/11 x64 desktop GUI, evolved from v2.0.0. Use only for media you are authorized to download.

## Smart Detection
Open Smart Detection, enter a page URL, choose a mode and click Scan website. Automatic first probes with yt-dlp. If unsupported or unavailable, it scans up to 2 MB of static HTML, then if needed renders the page in a fresh headless browser (Edge preferred; Chrome fallback). It inspects rendered media tags, recognized embedded players and top-level media network responses. Select an independently available candidate to transfer its URL to Download. Check format and quality, then click Download. A page may expose trailers as well as main content; choose explicitly.

Only available candidates can be selected. Independent probing does not transfer browser cookies, credentials, referer overrides or session tokens. Known restricted sources and encrypted main-page media halt relevant fallbacks. Cross-origin player network internals are not inspected, and common signed/session query URLs are excluded from discovery. This does not guarantee legal permission or that every protected site is detected. No DRM circumvention or login automation. Browser mode does not click play or consent dialogs, and it may miss streams requiring interaction or more than the short rendering interval. Native detection can still support sites where fallback detection does not.

Browser scanning requires an installed Microsoft Edge or Chrome; no extra browser download. Playwright driver is packaged in the EXE. Ordinary yt-dlp downloads remain available without those browsers. The previous download formats, trimming, progress, history, notifications, settings and repair are retained.

## Upgrade
AppId, AppUserModelID, installer asset name, exe name, repository, data directory and bin directory are unchanged. The new installer sets PYINSTALLER_RESET_ENVIRONMENT before launching the app and checks a named mutex for running v3+ instances. The updater launches a separate PowerShell helper with a fresh environment and waits for processes matching the installed executable to exit before starting Setup, without force-killing. The older v2.0.0 updater does not contain this fix: manually download and run the first v3 Setup after closing the old app (including any active processes). Keep your history/settings in %LOCALAPPDATA%\YouTubeDownloader; do not uninstall first.
If the old process locks the executable, restart Windows and run Setup without opening the app. Do not skip replacing the file.

## Publish from Windows PowerShell
```powershell
cd "$env:USERPROFILE\YouTubeDownloader"
git status
Expand-Archive -Path "$env:USERPROFILE\Downloads\UniversalMediaDownloader_v3.0.0.zip" -DestinationPath "$env:USERPROFILE\YouTubeDownloader" -Force
git add .
git status
git diff --cached --stat
git commit -m "Release v3.0.0 - Smart media detection and upgrade fixes"
git push origin main
git tag v3.0.0
git push origin v3.0.0
```
Wait for https://github.com/rpanayi/YouTubeDownloader/actions. After a successful release download https://github.com/rpanayi/YouTubeDownloader/releases/latest/download/YouTubeDownloader_Setup.exe. CI runs tests, packages Playwright, starts the frozen executable with --self-test to verify startup and the Playwright driver, then builds the installer and publishes both assets. Keep the existing repository and asset names.

## Verification
`python -m unittest discover -s tests -v` and `python -m compileall -q src tests` cover URL validation, command options, candidate discovery, deduplication, access-restriction behavior, update environment and existing settings. No network downloads or real Windows GUI tests were run in development. On Windows, test manual v2→v3 upgrade, ordinary YouTube download, a public embedded Vimeo player, static direct MP4, browser-only rendered media, blocked/DRM sources, and the next automatic update from v3. Test that the Pemptousia example finds its Vimeo iframe if rendered; it may report Restricted rather than make it downloadable. Check old history, notifications, queue and uninstall.
Installer/dependency assets are unsigned or upstream supplied; use trusted releases and device security settings.
