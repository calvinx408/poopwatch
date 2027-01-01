"""Entry point for the packaged PoopWatch.exe. Built by packaging/build_exe.ps1."""
import sys

from poopwatch.desktop import run

if __name__ == "__main__":
    sys.exit(run(no_watch="--no-watch" in sys.argv[1:]))
