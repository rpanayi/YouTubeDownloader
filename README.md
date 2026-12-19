# Universal Media Downloader — v2.0.0

Windows 10/11 x64 desktop GUI, evolved from YouTubeDownloader v1.2.1.
Use only for media you are authorized to download. No DRM circumvention or login automation.

## What's new
- HTTP(S) media URLs across yt-dlp supported websites, including generic pages and direct media.
- Platform identification from the parsed hostname; preview also displays yt-dlp's extractor.
- Universal URL validation for downloads, preview and clipboard; history gains a searchable platform column.
- Existing history entries infer their platform without rewriting or migrating the file.
- Playlist custom names include an item number and ID to prevent name collisions.
- Audio, trimming, subtitles, queue, progress, notifications, settings, diagnostics and repair are retained.
- MP4 compatibility mode requests H.264 and AAC; if the site does not report those codecs, turn off compatibility or try MKV. For audio-only sites choose MP3, M4A or WAV. WebM prefers native WebM and may transcode other formats.
- Preview availability, quality, subtitles, clips and collections depend on the extractor and the source. Direct links may not expose metadata before a download. Some sites require authorization, restrict content or change their APIs. No guarantee that every URL works.
- Playlist preview uses flat extraction; it reports the collection rather than per-item quality.

## Upgrade without losing data
The internal GitHub repository, AppId, AppUserModelID, app EXE name, installer filename, binary directory and LocalAppData storage paths are unchanged. Display name and shortcuts change to Universal Media Downloader. The installer removes the two old shortcut names and creates the new ones. The old icon is retained because it already represents media downloads. Settings and history remain in %LOCALAPPDATA%\YouTubeDownloader; dependencies remain in %LOCALAPPDATA%\Programs\YouTubeDownloader\bin. Do not uninstall the existing version first. Back up the data folder if desired.

## Publish from Windows PowerShell
Extract this ZIP into the existing checked-out repository (including .github and tests); keep .git and LICENSE. If you have local changes, review them first so you do not overwrite them.

```powershell
cd "$env:USERPROFILE\YouTubeDownloader"
git status
Expand-Archive -Path "$env:USERPROFILE\Downloads\UniversalMediaDownloader_v2.0.0.zip" -DestinationPath "$env:USERPROFILE\YouTubeDownloader" -Force
git add .
git status
git diff --cached --stat
git commit -m "Release v2.0.0 - Universal Media Downloader"
git push origin main
git tag v2.0.0
git push origin v2.0.0
```

Wait for https://github.com/rpanayi/YouTubeDownloader/actions to turn green. Windows CI executes unit tests before packaging. The previous updater searches for the same installer name, so it can still find the new release in System Diagnostics → Repair / check updates → Install available update (assuming the old updater is functioning). Otherwise close the app and download:
https://github.com/rpanayi/YouTubeDownloader/releases/latest/download/YouTubeDownloader_Setup.exe

Do not rename the release assets or the repository unless you also plan a compatibility migration.

## Validation
Run `python -m unittest discover -s tests -v` and `python -m compileall -q src tests` locally. These tests cover URL handling, platform detection, history compatibility, command arguments, stored settings and installer identity. They don't perform real network downloads or launch the GUI.

Windows acceptance checklist (after release):
1. Update from v1.2.1 and verify old history, preferences, shortcuts and notifications.
2. Test an authorized YouTube video and then an authorized Vimeo/TikTok or other supported media URL.
3. Test an authorized direct MP4 or HLS URL, including preview and download with compatibility disabled if codecs are unknown.
4. Test audio-only source, queue, cancel, trim, subtitles, playlist and history retry.
5. Check system diagnostics and repair; verify install/uninstall and native notification.
6. Verify that invalid URLs and unsupported or restricted sites are handled without an app crash.

The installer and dependencies are unsigned or upstream-supplied; use trusted releases, Windows security settings and permitted devices. Build/runtime tests on Windows and real website downloads remain necessary. The previous installer fetches dependencies directly from upstream HTTPS URLs, without pinned verification hashes.
