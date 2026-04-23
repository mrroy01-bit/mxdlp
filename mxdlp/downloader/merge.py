from pathlib import Path


def merge_segments(segments, output_path):
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)

    with output.open("wb") as handle:
        for segment in segments:
            if segment:
                handle.write(segment)
