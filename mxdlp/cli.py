import argparse

from mxdlp import __version__
from mxdlp.services.catalog import MXCatalogEngine
from mxdlp.services.search import MXSearch
from mxdlp.utils.ui import (
    print_banner,
    print_empty_results,
    print_error,
    print_media_selection,
    print_search_summary,
    print_status,
    print_success,
    print_warning,
    print_result_card,
)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="mx-dlp",
        description="Search MX Player titles, download them, or stream them in your player.",
        epilog=(
            "Examples:\n"
            "  mx-dlp --search \"cricket\"\n"
            "  mx-dlp --search \"pushpa\" --number 3\n"
            "  mx-dlp --search \"aashram\" --first --quality 720p\n"
            "  mx-dlp --url https://www.mxplayer.in/movie/watch-... --quality 1080p\n"
            "  mx-dlp --backend --number 10\n"
            "  mx-dlp --catalog https://www.mxplayer.in/web-series,https://www.mxplayer.in/movies\n"
            "  mx-dlp --search \"aashram\" --first --stream\n"
            "  mx-dlp --url https://www.mxplayer.in/movie/watch-... --stream --player mpv --player-arg=--fullscreen"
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
        help="process directly from an MX Player title or catalog URL",
    )
    mode_group.add_argument(
        "--backend",
        action="store_true",
        help="index the built-in MX backend sources (web-series, movies, new-release, list)",
    )
    mode_group.add_argument(
        "--catalog",
        metavar="PAGE_URLS",
        help="ingest one or more MX catalog page URLs (comma-separated)",
    )
    parser.add_argument(
        "-q",
        "--quality",
        default="720p",
        help="preferred quality target (default: 720p)",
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
        help="auto-select the first search result and start the download or streaming flow",
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help="stream in an external player instead of downloading",
    )
    parser.add_argument(
        "--player",
        choices=("auto", "mpv", "vlc"),
        default="auto",
        help="player to use with --stream (default: auto)",
    )
    parser.add_argument(
        "--player-path",
        metavar="BIN",
        help="path to a custom mpv/vlc executable",
    )
    parser.add_argument(
        "--player-arg",
        action="append",
        default=[],
        metavar="ARG",
        help="extra argument to pass to the external player; repeat as needed",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"mx-dlp {__version__}",
    )
    return parser


def run_pipeline(args, parser, url, title_hint=None):
    from mxdlp.core.pipeline import Pipeline

    action = "streaming" if args.stream else "download"

    try:
        Pipeline(
            url,
            args.quality,
            stream=args.stream,
            player=args.player,
            player_path=args.player_path,
            player_args=args.player_arg,
            title_hint=title_hint,
        ).run()
    except KeyboardInterrupt:
        raise
    except Exception as exc:
        print_error(str(exc))
        parser.exit(1)

    print_success(f"{action.capitalize()} flow finished.")


def show_results(results, label, args, parser):
    shown_results = results[:args.number]
    print_search_summary(label, len(shown_results), len(results))

    if args.first and shown_results:
        first_result = shown_results[0]
        action_label = "stream" if args.stream else "download"
        print_media_selection(first_result, args.quality, action_label)
        print_success(f"Handing off to the {action_label} pipeline.")
        run_pipeline(args, parser, first_result["url"], title_hint=first_result["title"])
        return

    for i, result in enumerate(shown_results, 1):
        print_result_card(i, result)

    if len(results) > len(shown_results):
        print_warning(
            f"{len(results) - len(shown_results)} more result(s) available. "
            f"Use --number {len(results)} to reveal more."
        )


def main():
    parser = build_parser()
    args = parser.parse_args()
    print_banner()

    if not args.search and not args.url and not args.backend and not args.catalog:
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

        show_results(results, args.search, args, parser)
        return

    if args.backend or args.catalog:
        try:
            engine = MXCatalogEngine.backend() if args.backend else MXCatalogEngine(args.catalog)
            source_count = len(engine.urls)
            print_status(f"Indexing {source_count} MX backend source(s)...")
            results = engine.fetch()
            if engine.last_errors:
                print_warning(
                    f"Skipped {len(engine.last_errors)} source(s) that failed. "
                    f"First error: {engine.last_errors[0]}"
                )
        except RuntimeError as exc:
            print_error(str(exc))
            parser.exit(1)

        if not results:
            print_empty_results("MX backend sources")
            return

        label = "MX backend" if args.backend else "MX catalog"
        show_results(results, label, args, parser)
        return

    if args.url:
        if MXCatalogEngine.looks_like_catalog_url(args.url):
            try:
                print_warning("Catalog page detected. Switching to backend indexing mode for this URL.")
                engine = MXCatalogEngine([args.url])
                results = engine.fetch()
                if engine.last_errors:
                    print_warning(
                        f"Skipped {len(engine.last_errors)} source(s) that failed. "
                        f"First error: {engine.last_errors[0]}"
                    )
            except RuntimeError as exc:
                print_error(str(exc))
                parser.exit(1)

            if not results:
                print_empty_results(args.url)
                return

            show_results(results, args.url, args, parser)
            return

        if args.stream:
            print_status(f"Starting streaming flow at {args.quality} via {args.player}.")
        else:
            print_status(f"Starting download flow at {args.quality}.")
        run_pipeline(args, parser, args.url)
