import yt_dlp
import requests
import urllib3
import re

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


def parse_vtt(vtt_text: str):
    lines = []
    for line in vtt_text.splitlines():
        line = line.strip()
        if not line:
            continue
        if "-->" in line:
            continue
        if line.upper() == "WEBVTT":
            continue
        if re.match(r"^\d+$", line):
            continue
        lines.append(line)
    return lines


def parse_json3(data: dict):
    lines = []
    for event in data.get("events", []):
        segs = event.get("segs", [])
        if not segs:
            continue
        text = "".join(seg.get("utf8", "") for seg in segs)
        text = text.replace("\n", " ").strip()
        if text:
            lines.append(text)
    return lines


def get_youtube_transcript(video_id: str):
    ydl_opts = {
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "quiet": True,
        "nocheckcertificate": True,  # ✅ Zscaler fix
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(
            f"https://www.youtube.com/watch?v={video_id}",
            download=False,
        )

    subs = info.get("automatic_captions") or info.get("subtitles")
    if not subs:
        raise RuntimeError("No subtitles available")

    lang = "en"
    entry = subs[lang][0]
    url = entry["url"]
    ext = entry["ext"]

    response = requests.get(url, verify=False)

    if ext == "vtt":
        return parse_vtt(response.text)

    if ext == "json3":
        return parse_json3(response.json())

    raise RuntimeError(f"Unsupported subtitle format: {ext}")


if __name__ == "__main__":
    transcript = get_youtube_transcript("zRtGL0-5rg4")
    print(transcript[:10])

# import feedparser

# # Replace with the RSS feed URL of your target YouTube channel
# rss_url = "https://www.youtube.com/feeds/videos.xml?channel_id=UC1234567890"

# # Parse the RSS feed
# feed = feedparser.parse(rss_url)
# print(feed)

# # Loop through the feed entries and extract video details
# for entry in feed.entries:
#     title = entry.title
#     link = entry.link
#     published = entry.published

#     print(f"Title: {title}")
#     print(f"URL: {link}")
#     print(f"Published Date: {published}\n")
