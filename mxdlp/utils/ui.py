import os
import shutil
import sys
import textwrap


RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[36m"
BLUE = "\033[34m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
WHITE = "\033[37m"


def _supports_color():
    return sys.stdout.isatty() and "NO_COLOR" not in os.environ


def style(text, *codes):
    if not _supports_color():
        return text
    return "".join(codes) + text + RESET


def terminal_width():
    return max(72, min(shutil.get_terminal_size((88, 20)).columns, 108))


def rule(label="", char="="):
    width = terminal_width()
    if not label:
        return char * width

    core = f" {label} "
    side = max(2, (width - len(core)) // 2)
    line = char * side + core + char * side
    return line[:width]


def print_banner():
    print(style(rule("MX-DLP", "="), BLUE, BOLD))
    print(style(" Premium MX Player downloader and streamer for search-first workflows", DIM))
    print(style(rule(char="="), BLUE, BOLD))


def print_status(message, prefix="INFO", color=CYAN):
    label = style(f"[{prefix}]", color, BOLD)
    print(f"{label} {message}")


def print_success(message):
    print_status(message, prefix="OK", color=GREEN)


def print_warning(message):
    print_status(message, prefix="WARN", color=YELLOW)


def print_error(message):
    print_status(message, prefix="ERR", color=RED)


def _wrap_block(text, indent, width=None):
    width = width or terminal_width()
    return textwrap.fill(
        text,
        width=width,
        initial_indent=indent,
        subsequent_indent=indent,
        break_long_words=False,
        break_on_hyphens=False,
    )


def _shorten(text, width):
    return textwrap.shorten(" ".join(text.split()), width=width, placeholder="...")


def print_search_summary(query, shown, total):
    print()
    print(style(rule("SEARCH RESULTS", "-"), CYAN, BOLD))
    print(f"{style(' Query   :', BOLD)} {query}")
    print(f"{style(' Showing :', BOLD)} {shown} of {total}")
    print(style(rule(char="-"), CYAN))


def print_empty_results(query):
    print()
    print(style(rule("NO RESULTS", "-"), YELLOW, BOLD))
    print(f"No matches found for {style(query, BOLD)}.")
    print("Try a broader title, a different spelling, or a movie/show name.")
    print(style(rule(char="-"), YELLOW))


def print_result_card(index, result):
    width = terminal_width()
    title = result.get("title", "Untitled")
    meta = [
        result.get("type"),
        result.get("year"),
        result.get("language"),
        result.get("source"),
    ]
    meta_line = " | ".join(str(item) for item in meta if item)
    description = result.get("description")

    heading = f"[{index:02d}] {title}"
    print(style(heading, WHITE, BOLD))
    if meta_line:
        print(_wrap_block(meta_line, "     "))
    if description:
        print(_wrap_block(_shorten(description, width - 10), "     "))
    print(f"     {result['url']}")
    print(style("-" * width, DIM))


def print_media_selection(result, quality, action):
    print()
    print(style(rule("AUTO SELECT", "-"), GREEN, BOLD))
    print(_wrap_block(result["title"], " Title   : "))
    print(_wrap_block(result["url"], " URL     : "))
    print(f"{style(' Action  :', BOLD)} {action}")
    print(f"{style(' Quality :', BOLD)} {quality}")
    print(style(rule(char="-"), GREEN))


def print_download_selection(result, quality):
    print_media_selection(result, quality, "download")
