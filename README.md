# YouTube Downloader
Windows x64 GUI. Download only material you are authorized to download.

## Release
Copy these files into the cloned repository (including .github). Commit, push main, then push tag v1.0.0. Check Actions and Releases. For subsequent releases update VERSION in src/dependencies.py before tagging.

Setup embeds the application EXE and downloads dependencies into its own bin directory. It does not require Python or system PATH changes. Preferences remain in LocalAppData after uninstall. The application checks for releases and opens the release page for manual installation. Startup repairs missing dependencies and optionally runs yt-dlp -U. Downloads require internet access. Dependency downloads use upstream HTTPS release URLs, not pinned hashes. Unsigned binaries may trigger SmartScreen. Windows runtime testing is required.
