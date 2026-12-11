"""Writes the demo video's captions as SubRip (.srt) from the generated video/index.html.

    python3 video/srt.py [video/index.html] [video/demo.srt]

The captions are the same groups, at the same times, as the ones burnt into the video, so the file
can be uploaded next to it.
"""
import html
import re
import sys

CAP = re.compile(r'<div id="cap-[^"]+" class="clip cap" data-start="([\d.]+)" data-duration="([\d.]+)"[^>]*><span>(.*?)</span></div>')


def stamp(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def captions(page):
    """[(start, end, text)] sorted by start."""
    out = [(float(a), float(a) + float(d), html.unescape(t)) for a, d, t in CAP.findall(page)]
    return sorted(out)


def to_srt(caps):
    return "".join(f"{n}\n{stamp(a)} --> {stamp(b)}\n{t}\n\n" for n, (a, b, t) in enumerate(caps, 1))


def main(argv):
    src = argv[1] if len(argv) > 1 else "video/index.html"
    dst = argv[2] if len(argv) > 2 else "video/demo.srt"
    with open(src, encoding="utf-8") as f:
        caps = captions(f.read())
    if not caps:
        sys.exit(f"srt.py: no captions in {src}")
    with open(dst, "w", encoding="utf-8") as f:
        f.write(to_srt(caps))
    print(f"srt.py: {len(caps)} captions -> {dst}")


if __name__ == "__main__":
    main(sys.argv)
