import subprocess


class FFmpegDownloader:
    def __init__(self, mpd_url):
        self.mpd_url = mpd_url

    def download(self, output="output.mp4"):
        headers = (
            "Referer: https://www.mxplayer.in\r\n"
            "Origin: https://www.mxplayer.in\r\n"
            "User-Agent: Mozilla/5.0\r\n"
        )

        cmd = [
            "ffmpeg",
            "-headers", headers,
            "-i", self.mpd_url,
            "-c", "copy",
            output
        ]

        subprocess.run(cmd)