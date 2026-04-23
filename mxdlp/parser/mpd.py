import requests
import xml.etree.ElementTree as ET


class MPDParser:
    def __init__(self, mpd_url):
        self.mpd_url = mpd_url

    def parse(self):
        xml = requests.get(self.mpd_url).text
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