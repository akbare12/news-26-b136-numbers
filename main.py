"""Copy the pre-rendered front page into the grader output directory.

The image itself is rendered at build time by gen.py (Pillow) and
committed to this repository as entry.png.  This module is deliberately
standard-library only: the grader runs with no third-party packages
installed, so importing PIL or numpy here would fail the run.
"""
import os
import shutil
import sys


# The grader sets MAKEFUN_OUTPUT_DIR; fall back to a local "out" folder
# so the module can also be exercised by hand.
DEFAULT_OUTPUT_DIR = "out"

# One mebibyte: the bounty caps the entry at 1024x1024 px and 1 MiB.
MAX_BYTES = 1024 * 1024


def entry_source():
    """Absolute path of the entry image shipped in this repository.

    The file is committed alongside this module, so the copy works
    from any working directory the grader chooses.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "entry.png")


def output_path():
    """Absolute path of the entry image inside the grader output dir."""
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", DEFAULT_OUTPUT_DIR)
    return os.path.join(out_dir, "entry.png")


def main():
    """Copy entry.png to the output directory and check its size."""
    src = entry_source()
    dst = output_path()
    if not os.path.isfile(src):
        print("entry.png missing next to main.py", file=sys.stderr)
        return 1
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.abspath(src) != os.path.abspath(dst):
        shutil.copyfile(src, dst)
    size = os.path.getsize(dst)
    if size > MAX_BYTES:
        print("entry.png is %d bytes, over the 1 MiB cap" % size,
              file=sys.stderr)
        return 1
    # A successful copy is quiet except for one confirmation line, so
    # the grader log shows the exact byte count that was delivered.
    print("copied entry.png (%d bytes) to %s" % (size, dst))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
