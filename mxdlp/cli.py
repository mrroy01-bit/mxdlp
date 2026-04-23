import argparse

from mxdlp import __version__
from mxdlp.services.search import MXSearch
from mxdlp.utils.ui import (
    print_banner,
    print_download_selection,
    print_empty_results,
    print_error,
    print_search_summary,
    print_status,
    print_success,
    print_warning,
    print_result_card,
)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="mx-dlp",
        description="Search MX Player titles and trigger downloads from the terminal.",
        epilog=(
            "Examples:\n"
            "  mx-dlp --search \"cricket\"\n"
            "  mx-dlp --search \"pushpa\" --number 3\n"
            "  mx-dlp --search \"aashram\" --first --quality 720p\n"
            "  mx-dlp --url https://www.mxplayer.in/movie/watch-... --quality 1080p"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--search",
        metavar="QUERY",
        help="search MX Player and print curated results",
    )
    mode_group.add_argument(
        "--url",
        metavar="VIDEO_URL",
        help="download directly from an MX Player title URL",
    )
    parser.add_argument(
        "-q",
        "--quality",
        default="720p",
        help="preferred quality for downloads (default: 720p)",
    )
    parser.add_argument(
        "-n",
        "--number",
        type=int,
        default=5,
        help="number of search results to show (default: 5)",
    )
    parser.add_argument(
        "--first",
        action="store_true",
        help="auto-select the first search result and start the download flow",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"mx-dlp {__version__}",
    )
    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()
    print_banner()

    if not args.search and not args.url:
        print()
        parser.print_help()
        return

    if args.number < 1:
        parser.exit(2, "Error: --number must be at least 1.\n")

    if args.search:
        try:
            print_status(f'Looking up "{args.search}" on MX Player...')
            search = MXSearch(args.search)
            results = search.fetch()
        except RuntimeError as exc:
            print_error(str(exc))
            parser.exit(1)

        if not results:
            print_empty_results(args.search)
            return

        shown_results = results[:args.number]
        print_search_summary(args.search, len(shown_results), len(results))

        if args.first and shown_results:
            from mxdlp.core.pipeline import Pipeline

            first_result = shown_results[0]
            print_download_selection(first_result, args.quality)
            print_success("Handing off to the download pipeline.")
            first_url = first_result["url"]
            Pipeline(first_url, args.quality).run()
            return

        for i, result in enumerate(shown_results, 1):
            print_result_card(i, result)

        if len(results) > len(shown_results):
            print_warning(
                f"{len(results) - len(shown_results)} more result(s) available. "
                f"Use --number {len(results)} to reveal more."
            )
        return

    if args.url:
        from mxdlp.core.pipeline import Pipeline

        print_status(f"Starting download flow at {args.quality}.")
        Pipeline(args.url, args.quality).run()
