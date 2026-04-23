import requests
from concurrent.futures import ThreadPoolExecutor, as_completed


def download_segment(url, headers, i):
    r = requests.get(url, headers=headers)
    return i, r.content


def download_stream(stream, headers, total_segments=200):
    base = stream["base_url"]
    media = stream["media"]

    urls = [
        base + media.replace("$Number$", str(i))
        for i in range(stream["start"], stream["start"] + total_segments)
    ]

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