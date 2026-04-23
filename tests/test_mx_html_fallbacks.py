import unittest

from mxdlp.extractor.mxplayer import MXPlayerExtractor
from mxdlp.parser.mpd import MPDParser
from mxdlp.services.catalog import MXCatalogEngine


TITLE_HTML = """
<html>
  <head>
    <title>Watch Street Dancer 3D Full Movie Online for Free in HD | Amazon MX Player</title>
    <meta property="og:title" content="Watch Street Dancer 3D Full Movie Online for Free in HD | Amazon MX Player">
    <script type="application/ld+json">
      [
        {
          "@context": "https://schema.org",
          "@type": "Movie",
          "name": [{"@language": "en-IN", "@value": "Street Dancer 3D"}]
        },
        {
          "@context": "https://schema.org",
          "@type": "VideoObject",
          "name": "Street Dancer 3D",
          "contentUrl": "https://cdn.example.com/video/movie/dash/main.mpd"
        }
      ]
    </script>
  </head>
  <body></body>
</html>
"""

CATALOG_HTML = """
<html>
  <head>
    <title>Movies Online | Amazon MX Player</title>
  </head>
  <body>
    <a href="/movie/watch-first-title-123"><span>First Title</span></a>
    <a href="/show/watch-second-title-456">Second Title</a>
    <a href="/movie/watch-first-title-123">Duplicate First Title</a>
    <a href="/privacy-policy">Privacy Policy</a>
  </body>
</html>
"""

MPD_XML = """<?xml version="1.0" encoding="UTF-8"?>
<MPD xmlns="urn:mpeg:dash:schema:mpd:2011">
  <Period id="0" start="PT0S">
    <AdaptationSet id="0" contentType="video">
      <Representation id="3" bandwidth="14871958" width="1714" height="720">
        <SegmentTemplate initialization="h264_high_segments/h264_720_high_3000k.mp4" media="h264_high_segments/h264_720_high_3000k_$Number$.m4s" startNumber="1">
          <SegmentTimeline>
            <S t="0" d="73728" r="2"/>
            <S t="221184" d="49152"/>
          </SegmentTimeline>
        </SegmentTemplate>
      </Representation>
    </AdaptationSet>
  </Period>
</MPD>
"""


class MXPlayerExtractorHtmlFallbackTests(unittest.TestCase):
    def test_extracts_mpd_and_title_from_json_ld_when_next_data_is_missing(self):
        extractor = MXPlayerExtractor("https://www.mxplayer.in/movie/watch-example")
        extractor.get_page = lambda: TITLE_HTML

        result = extractor.extract_stream_data()

        self.assertEqual(result["title"], "Street Dancer 3D")
        self.assertEqual(result["mpd_url"], "https://cdn.example.com/video/movie/dash/main.mpd")


class MXCatalogEngineHtmlFallbackTests(unittest.TestCase):
    def test_extracts_title_urls_from_html_when_next_data_is_missing(self):
        engine = MXCatalogEngine(["https://www.mxplayer.in/movies"])

        results = engine.extract_results(
            {"html": CATALOG_HTML, "next_data": None},
            "Movies Online",
        )

        self.assertEqual(
            results,
            [
                {
                    "title": "First Title",
                    "url": "https://www.mxplayer.in/movie/watch-first-title-123",
                    "type": "Movie",
                    "year": None,
                    "language": None,
                    "description": None,
                    "source": "Movies Online",
                },
                {
                    "title": "Second Title",
                    "url": "https://www.mxplayer.in/show/watch-second-title-456",
                    "type": "Show",
                    "year": None,
                    "language": None,
                    "description": None,
                    "source": "Movies Online",
                },
            ],
        )

    def test_skips_failed_sources_when_other_catalog_pages_succeed(self):
        engine = MXCatalogEngine(
            [
                "https://www.mxplayer.in/movies",
                "https://www.mxplayer.in/list",
            ]
        )

        def fake_fetch(url):
            if url.endswith("/list"):
                raise RuntimeError("MX catalog page returned HTTP 404: https://www.mxplayer.in/list")
            return {"html": CATALOG_HTML, "next_data": None}

        engine.fetch_page_payload = fake_fetch

        results = engine.fetch()

        self.assertEqual(len(results), 2)
        self.assertEqual(
            engine.last_errors,
            ["MX catalog page returned HTTP 404: https://www.mxplayer.in/list"],
        )


class MPDParserTests(unittest.TestCase):
    def test_parses_relative_segment_template_without_base_url(self):
        parser = MPDParser("https://cdn.example.com/video/movie/dash/main.mpd")

        class Response:
            text = MPD_XML

            @staticmethod
            def raise_for_status():
                return None

        import mxdlp.parser.mpd as mpd_module

        original_get = mpd_module.requests.get
        mpd_module.requests.get = lambda *args, **kwargs: Response()
        try:
            streams = parser.parse()
        finally:
            mpd_module.requests.get = original_get

        self.assertEqual(
            streams,
            [
                {
                    "quality": "720p",
                    "bandwidth": 14871958,
                    "base_url": "https://cdn.example.com/video/movie/dash/",
                    "media": "h264_high_segments/h264_720_high_3000k_$Number$.m4s",
                    "init": "h264_high_segments/h264_720_high_3000k.mp4",
                    "start": 1,
                    "segment_count": 4,
                }
            ],
        )


if __name__ == "__main__":
    unittest.main()
