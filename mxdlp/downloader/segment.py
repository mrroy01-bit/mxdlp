import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin


def download_segment(url, headers, i):
    r = requests.get(url, headers=headers, timeout=30)
    r.raise_for_status()
    return i, r.content


def download_stream(stream, headers, total_segments=200):
    base = stream["base_url"]
    media = stream["media"]
    segment_count = stream.get("segment_count") or total_segments

    urls = []
    if stream.get("init"):
        urls.append(urljoin(base, stream["init"]))

    urls.extend(
        urljoin(base, media.replace("$Number$", str(i)))
        for i in range(stream["start"], stream["start"] + segment_count)
    )

    segments = [None] * len(urls)

    with ThreadPoolExecutor(max_workers=10) as exe:
        futures = [
            exe.submit(download_segment, u, headers, i)
            for i, u in enumerate(urls)
        ]

        for f in as_completed(futures):
            i, data = f.result()
            segments[i] = data

    return segments
