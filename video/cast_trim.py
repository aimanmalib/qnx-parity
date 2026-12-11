"""Caps the idle gaps of an asciinema v2 take and moves the @mark times with them.

    python3 video/cast_trim.py IN.cast MARKS.txt OUT.cast OUT-MARKS.json [--idle S]

Waiting while the target builds is cut to at most S seconds of screen time (default 1.5), so the take
shows no wall-clock length. OUT-MARKS.json maps each mark name to its time in the trimmed take.
"""
import argparse
import json


def trim(events, idle):
    """[(t, kind, data)] -> same events with every gap capped at ``idle``; also the time map function."""
    out, shift, prev = [], 0.0, 0.0
    cuts = []  # (original time, cumulative shift after it)
    for t, kind, data in events:
        gap = t - prev
        if gap > idle:
            shift += gap - idle
            cuts.append((t, shift))
        prev = t
        out.append([round(t - shift, 6), kind, data])

    def at(t):
        s = 0.0
        for when, total in cuts:
            if when <= t:
                s = total
        return round(t - s, 3)
    return out, at


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cast")
    ap.add_argument("marks")
    ap.add_argument("out")
    ap.add_argument("out_marks")
    ap.add_argument("--idle", type=float, default=1.5)
    a = ap.parse_args()
    with open(a.cast, encoding="utf-8") as f:
        head, *rows = [json.loads(line) for line in f if line.strip()]
    events, at = trim(rows, a.idle)
    marks = {}
    with open(a.marks, encoding="utf-8") as f:
        for line in f:
            name, t = line.split()
            marks[name] = at(float(t))
    marks["end"] = events[-1][0] if events else 0.0
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(json.dumps(head) + "\n")
        f.writelines(json.dumps(e) + "\n" for e in events)
    with open(a.out_marks, "w", encoding="utf-8") as f:
        json.dump(marks, f, indent=1)
        f.write("\n")
    print(json.dumps(marks))


if __name__ == "__main__":
    main()
