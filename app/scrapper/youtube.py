from datetime import datetime, timedelta, timezone
from typing import List,Optional
import os 
import feedparser
from pydantic import BaseModel
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api import TranscriptsDisabled, NoTranscriptFound
from youtube_transcript_api.proxies import WebshareProxyConfig
import yt_dlp
import requests
import urllib3
import re

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class Transcript(BaseModel):
    text: str

class Channelvideo(BaseModel):
    title: str
    url: str
    video_id: str
    published_at: datetime
    description: str
    transcript: Optional[str] = None

class YouTubeScraper:
    def __init__(self):
        proxy_congfig = None
        proxy_username = os.getenv("PROXY_USERNAME")
        proxy_password = os.getenv("PROXY_PASSWORD")

        if proxy_username and proxy_password:
            proxy_congfig = WebshareProxyConfig(
                username=proxy_username,
                password=proxy_password
            )
        self.transcript_api = YouTubeTranscriptApi(proxy_config=proxy_congfig)

    def _get_rss_url(self, channel_id: str) -> str:
            return f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}"

        
    def _extract_video_id(self, video_url: str) -> str:
            if "youtube.com/watch?v=" in video_url:
                return video_url.split("v=")[-1].split("&")[0]
            if "youtube.com/shorts/" in video_url:
                return video_url.split("shorts/")[-1].split("?")[0]
            if "youtu.be/" in video_url:
                return video_url.split("youtu.be/")[-1].split("?")[0]
            return video_url
        
    def parse_vtt(self, vtt_text: str):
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
    


    def parse_json3(self,data: dict):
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


    def get_youtube_transcript(self,video_id: str):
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
            return self.parse_vtt(response.text)

        if ext == "json3":
            return self.parse_json3(response.json())

        raise RuntimeError(f"Unsupported subtitle format: {ext}")


                
    def get_latest_videos(self, channel_id: str, hours: int = 24) -> list[Channelvideo]:
                url = self._get_rss_url(channel_id)
                print(url)
                feed = feedparser.parse(self._get_rss_url(channel_id))
                print("#########################",feed)
                print(f"Fetched {len(feed.entries)} entries from RSS feed.")
                if not feed.entries:
                    return []
                
                cutoff_time = datetime.now(timezone.utc) - timedelta(hours=hours)
                videos = []

                for entry in feed.entries:
                    if "/shorts/" in entry.link:
                        continue
                    published_at = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
                    if published_at >= cutoff_time:
                        print("jhbvjub")
                        video_id = self._extract_video_id(entry.link)
                        print(video_id)
                        # Transcript = self.get_youtube_transcript(video_id)
                        # print(Transcript)
                        # if not Transcript:
                        #      continue
                        # clean_trans = self.normalize_transcript(Transcript)
                        videos.append(Channelvideo(
                        title=entry.title,
                        url=entry.link,
                        video_id=video_id,
                        published_at=published_at,
                        description=entry.summary,
                        # transcript=clean_trans
                    ))
                return videos
    
    
    def normalize_transcript(self,transcript_lines: list[str]) -> str:
        cleaned = []

        for line in transcript_lines:
            # Remove >> or &gt;&gt;
            line = re.sub(r'(&gt;&gt;|>>)', '', line)

            # Normalize spaces
            line = line.strip()

            if line:
                cleaned.append(line)

        # Join into a single paragraph
        return " ".join(cleaned[:10])

        
    def scrape_channel(self, channel_id: str, hours: int = 150) -> List[Channelvideo]:    
            videos = self.get_latest_videos(channel_id, hours)
            print(videos)
            result = []
            for video in videos:
                print(f"Processing video: {video.title} (ID: {video.video_id})")
                Transcript = self.get_youtube_transcript(video.video_id)
                if not Transcript:
                     continue
                clean_trans = self.normalize_transcript(Transcript)
                result.append(clean_trans)  
            #     ''' u just appending transcripts of the videos or normalizing but we need in the format of the channel video which include transcript os the given video'''
            return result
    
if __name__ == "__main__":
    scraper = YouTubeScraper()
    # transcript: Transcript = scraper.get_youtube_transcript("jqd6_bbjhS8")
    # print(transcript.text)
    # channel_videos: List[Channelvideo] = scraper.scrape_channel("UCn8ujwUInbJkBhffxqAPBVQ", hours=200)
    tra= scraper.get_youtube_transcript("jqd6_bbjhS8")
    print(tra)
    res = scraper.scrape_channel("UCDyz_T0uPt66D_b4kukhdDA", hours=200)
    print(res)
