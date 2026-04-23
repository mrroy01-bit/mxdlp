from dataclasses import dataclass

from mxdlp.extractor.mxplayer import MXPlayerExtractor
from mxdlp.parser.mpd import MPDParser
from mxdlp.downloader.segment import download_stream
from mxdlp.downloader.merge import merge_segments
from mxdlp.player.external import launch_stream
from mxdlp.utils.headers import get_headers
from mxdlp.utils.logger import log


@dataclass
class ResolvedMedia:
    title: str
    mpd_url: str
    stream: dict
    headers: dict


class Pipeline:
    def __init__(
        self,
        url,
        quality,
        stream=False,
        player="auto",
        player_path=None,
        player_args=None,
        title_hint=None,
    ):
        self.url = url
        self.quality = quality
        self.stream_mode = stream
        self.player = player
        self.player_path = player_path
        self.player_args = list(player_args or [])
        self.title_hint = title_hint

    def run(self):
        media = self.resolve()

        if self.stream_mode:
            self.stream(media)
            return

        self.download(media)

    def resolve(self):
        log("Extracting MPD...")
        extractor = MXPlayerExtractor(self.url)
        stream_data = extractor.extract_stream_data()
        headers = get_headers()

        log("Parsing MPD...")
        parser = MPDParser(stream_data["mpd_url"], headers=headers)
        streams = parser.parse()
        if not streams:
            raise RuntimeError("No playable video streams were found in the MX Player manifest.")

        stream = next((s for s in streams if s["quality"] == self.quality), None)
        if stream is None:
            stream = streams[0]
            log(f"Requested {self.quality} unavailable. Falling back to {stream['quality']}.")
        else:
            log(f"Selected: {stream['quality']}")
        return ResolvedMedia(
            title=self.title_hint or stream_data["title"],
            mpd_url=stream_data["mpd_url"],
            stream=stream,
            headers=headers,
        )

    def download(self, media):
        log("Downloading stream segments...")
        segments = download_stream(media.stream, media.headers)
        merge_segments(segments, f"{media.stream['quality']}.mp4")

        log("Download complete!")

    def stream(self, media):
        log(f"Streaming {media.title}...")
        launch_stream(
            media.mpd_url,
            media.headers,
            player=self.player,
            player_path=self.player_path,
            player_args=self.player_args,
            title=media.title,
        )
