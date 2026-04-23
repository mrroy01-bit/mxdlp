from mxdlp.extractor.mxplayer import MXPlayerExtractor
from mxdlp.parser.mpd import MPDParser
from mxdlp.downloader.segment import download_stream
from mxdlp.downloader.merge import merge_segments
from mxdlp.utils.headers import get_headers
from mxdlp.utils.logger import log


class Pipeline:
    def __init__(self, url, quality):
        self.url = url
        self.quality = quality

    def run(self):
        log("Extracting MPD...")
        extractor = MXPlayerExtractor(self.url)
        mpd_url = extractor.get_mpd()

        log("Parsing MPD...")
        parser = MPDParser(mpd_url)
        streams = parser.parse()

        stream = next(
            (s for s in streams if s["quality"] == self.quality),
            streams[0]
        )

        log(f"Selected: {stream['quality']}")

        segments = download_stream(stream, get_headers())
        merge_segments(segments, f"{stream['quality']}.mp4")

        log("Download complete!")