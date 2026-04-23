import requests
import xml.etree.ElementTree as ET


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

        for rep in root.findall(".//mpd:Representation", ns):
            height = rep.attrib.get("height")
            bandwidth = rep.attrib.get("bandwidth")

            base = rep.find("mpd:BaseURL", ns)
            template = rep.find("mpd:SegmentTemplate", ns)

            if height and base is not None and template is not None:
                streams.append({
                    "quality": f"{height}p",
                    "bandwidth": int(bandwidth),
                    "base_url": base.text,
                    "media": template.attrib.get("media"),
                    "init": template.attrib.get("initialization"),
                    "start": int(template.attrib.get("startNumber", 1))
                })

        streams.sort(key=lambda x: x["bandwidth"], reverse=True)
        return streams
