"""URL validation and platform labels. yt-dlp determines actual support."""
from urllib.parse import urlsplit
import ipaddress

PLATFORMS = {
    'YouTube': ('youtube.com', 'youtu.be', 'youtube-nocookie.com'),
    'Facebook': ('facebook.com', 'fb.watch', 'fb.com'),
    'Instagram': ('instagram.com',),
    'TikTok': ('tiktok.com',),
    'Vimeo': ('vimeo.com',),
    'X / Twitter': ('x.com', 'twitter.com', 't.co'),
    'Dailymotion': ('dailymotion.com', 'dai.ly'),
    'Twitch': ('twitch.tv',),
    'Reddit': ('reddit.com', 'redd.it'),
    'SoundCloud': ('soundcloud.com',),
    'TED': ('ted.com',),
    'Internet Archive': ('archive.org',),
    'Rumble': ('rumble.com',),
    'Bilibili': ('bilibili.com', 'b23.tv'),
    'Bandcamp': ('bandcamp.com',),
    'Mixcloud': ('mixcloud.com',),
}
MEDIA_EXTENSIONS = {'.mp4', '.mkv', '.webm', '.mov', '.m4v', '.mp3', '.wav', '.m4a', '.ogg', '.flac', '.m3u8', '.mpd', '.aac', '.opus'}

def valid_url(value):
    """Only explicit HTTP(S) links, no credentials or embedded whitespace."""
    if not isinstance(value, str):
        return False
    value = value.strip()
    if not value or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in value) or '\\' in value:
        return False
    try:
        p = urlsplit(value)
        host = p.hostname
        if p.scheme.lower() not in ('http', 'https') or not host or p.username is not None or p.password is not None:
            return False
        _ = p.port
        try:
            ipaddress.ip_address(host)
            return True
        except ValueError:
            host = host.rstrip('.').encode('idna').decode('ascii')
            return len(host) <= 253 and all(part and len(part) <= 63 and part[0] != '-' and part[-1] != '-' and all(c.isalnum() or c == '-' for c in part) for part in host.split('.'))
    except (ValueError, UnicodeError):
        return False

def platform_for(value):
    if not valid_url(value):
        return ''
    p = urlsplit(value.strip())
    host = p.hostname.lower().rstrip('.')
    for platform, domains in PLATFORMS.items():
        if any(host == d or host.endswith('.' + d) for d in domains):
            return platform
    if any(p.path.lower().endswith(ext) for ext in MEDIA_EXTENSIONS):
        return 'Direct media'
    return host

def history_platform(record):
    return record.get('platform') or platform_for(record.get('url', '')) or 'Unknown'
