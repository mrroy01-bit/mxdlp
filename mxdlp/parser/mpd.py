import requests
import xml.etree.ElementTree as ET
from urllib.parse import urljoin


class MPDParser:
    def __init__(self, mpd_url, headers=None):
        self.mpd_url = mpd_url
        self.headers = headers or {}

    def parse(self):
        response = requests.get(self.mpd_url, headers=self.headers, timeout=30)
        response.raise_for_status()
        xml = response.text
        root = ET.fromstring(xml)

        ns = {"mpd": "urn:mpeg:dash:schema:mpd:2011"}
        streams = []
        mpd_base_url = self.mpd_url.rsplit("/", 1)[0] + "/"

        for adaptation in root.findall(".//mpd:AdaptationSet", ns):
            if adaptation.attrib.get("contentType") != "video":
                continue

            adaptation_base = adaptation.find("mpd:BaseURL", ns)
            adaptation_template = adaptation.find("mpd:SegmentTemplate", ns)

            for rep in adaptation.findall("mpd:Representation", ns):
                height = rep.attrib.get("height")
                bandwidth = rep.attrib.get("bandwidth")
                if not height or not bandwidth:
                    continue

                base = rep.find("mpd:BaseURL", ns)
                if base is None:
                    base = adaptation_base

                template = rep.find("mpd:SegmentTemplate", ns)
                if template is None:
                    template = adaptation_template
                if template is None:
                    continue

                base_url = mpd_base_url
                if base is not None and base.text:
                    base_url = urljoin(mpd_base_url, base.text)

                streams.append({
                    "quality": f"{height}p",
                    "bandwidth": int(bandwidth),
                    "base_url": base_url,
                    "media": template.attrib.get("media"),
                    "init": template.attrib.get("initialization"),
                    "start": int(template.attrib.get("startNumber", 1)),
                    "segment_count": self.extract_segment_count(template, ns),
                })

        streams.sort(key=lambda x: x["bandwidth"], reverse=True)
        return streams

    def extract_segment_count(self, template, ns):
        timeline = template.find("mpd:SegmentTimeline", ns)
        if timeline is None:
            return None

        total = 0
        for segment in timeline.findall("mpd:S", ns):
            total += int(segment.attrib.get("r", 0)) + 1

        return total or None
