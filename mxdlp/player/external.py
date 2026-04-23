from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from mxdlp.utils.logger import log


AUTO_PLAYER_ORDER = ("mpv", "vlc")


def launch_stream(mpd_url, headers, player="auto", player_path=None, player_args=None, title=None):
    player_args = list(player_args or [])
    player_name, binary = resolve_player(player, player_path)

    if player_name == "mpv":
        return launch_mpv(binary, mpd_url, headers, player_args, title)

    return launch_vlc(binary, mpd_url, headers, player_args, title)


def resolve_player(player, player_path=None):
    if player_path:
        binary = player_path
        if player == "auto":
            player = infer_player_name(player_path)
        validate_player_runtime(player, binary)
        return player, binary

    if player == "auto":
        for candidate in AUTO_PLAYER_ORDER:
            binary = shutil.which(candidate)
            if binary and player_ready(candidate):
                return candidate, binary

        raise RuntimeError(
            "No supported streaming player found. Install mpv, or install vlc together "
            "with ffmpeg for bridged playback."
        )

    binary = shutil.which(player)
    if not binary:
        raise RuntimeError(
            f"Requested player '{player}' was not found on PATH. "
            f"Use --player-path to point at a custom {player} binary."
        )

    validate_player_runtime(player, binary)
    return player, binary


def infer_player_name(player_path):
    name = Path(player_path).name.lower()
    if "vlc" in name:
        return "vlc"
    return "mpv"


def player_ready(player):
    if player == "vlc":
        return shutil.which("ffmpeg") is not None
    return True


def validate_player_runtime(player, binary):
    if not shutil.which(binary) and not Path(binary).exists():
        raise RuntimeError(f"Player binary not found: {binary}")

    if player == "vlc" and shutil.which("ffmpeg") is None:
        raise RuntimeError(
            "VLC streaming requires ffmpeg to bridge the protected DASH stream. "
            "Install ffmpeg or switch to --player mpv."
        )


def launch_mpv(binary, mpd_url, headers, player_args, title=None):
    command = [
        binary,
        "--force-window=yes",
        f"--user-agent={headers['User-Agent']}",
        f"--referrer={headers['Referer']}",
        f"--http-header-fields=Origin: {headers['Origin']}",
    ]

    if title:
        command.append(f"--title={title}")

    command.extend(player_args)
    command.append(mpd_url)

    log("Launching mpv in direct streaming mode...")
    return run_process(command, "mpv")


def launch_vlc(binary, mpd_url, headers, player_args, title=None):
    ffmpeg_binary = shutil.which("ffmpeg")
    ffmpeg_command = [
        ffmpeg_binary,
        "-nostdin",
        "-loglevel",
        "warning",
        "-headers",
        format_ffmpeg_headers(headers),
        "-i",
        mpd_url,
        "-c",
        "copy",
        "-f",
        "matroska",
        "-",
    ]

    player_command = [binary, *player_args]
    player_command.append("-")

    log("Launching vlc through an ffmpeg stream bridge...")

    ffmpeg_process = subprocess.Popen(
        ffmpeg_command,
        stdout=subprocess.PIPE,
    )

    player_process = None

    try:
        player_process = subprocess.Popen(
            player_command,
            stdin=ffmpeg_process.stdout,
        )
        if ffmpeg_process.stdout is not None:
            ffmpeg_process.stdout.close()

        player_code = player_process.wait()
        ffmpeg_code = ffmpeg_process.wait()
    except KeyboardInterrupt:
        if player_process is not None:
            player_process.terminate()
        ffmpeg_process.terminate()
        raise

    if player_code != 0:
        raise RuntimeError(f"vlc exited with status {player_code}.")

    if ffmpeg_code != 0:
        raise RuntimeError(f"ffmpeg bridge exited with status {ffmpeg_code}.")

    return player_code


def format_ffmpeg_headers(headers):
    return "".join(f"{name}: {value}\r\n" for name, value in headers.items())


def run_process(command, label):
    try:
        result = subprocess.run(command, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError(f"{label} is not installed or not available on PATH.") from exc

    if result.returncode != 0:
        raise RuntimeError(f"{label} exited with status {result.returncode}.")

    return result.returncode
