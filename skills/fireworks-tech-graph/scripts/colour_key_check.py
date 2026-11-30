"""Check that a diagram spec explains its fill colours with a colour key.

Local to this fork (references/nick-windows-notes.md, Trap 5). `fireworks.py check` asks for a legend
for arrow types only, so a spec can colour its boxes five ways and never say what a colour means.

Rule: when the nodes outside the key use two or more fill colours, the spec has a key container
(id `key`, or a label that starts "Colour key"), and every one of those colours sits on exactly one
node inside it.

Usage:
  py -I colour_key_check.py <spec.json> [<spec.json> ...]

Exit code 0 = every spec passes, 1 = a spec fails (a FAIL line names the colour), 2 = a spec was not read.
"""
import json
import sys


def _inside(node, box):
    return (box["x"] <= node.get("x", -1) <= box["x"] + box["width"]
            and box["y"] <= node.get("y", -1) <= box["y"] + box["height"])


def _is_key(container):
    """The colour key: id `key`, or a label that starts 'Colour key' / 'Color key'."""
    label = str(container.get("label", "")).strip().lower()
    return str(container.get("id", "")).lower() == "key" or label.startswith(("colour key", "color key"))


def check(spec):
    """Return (problems, notes) for one spec dict."""
    keys = [c for c in spec.get("containers", []) if _is_key(c)]
    in_key, outside = [], []
    for n in spec.get("nodes", []):
        (in_key if any(_inside(n, k) for k in keys) else outside).append(n)
    used = {}
    for n in outside:
        if n.get("fill"):
            used.setdefault(n["fill"].lower(), []).append(n.get("id"))
    if len(used) < 2:
        return [], ["%d fill colour(s) outside a key: no colour key needed" % len(used)]
    if not keys:
        return ["%d fill colours are used (%s) and the spec has no colour key container"
                % (len(used), ", ".join(sorted(used)))], []
    shown = {}
    for n in in_key:
        if n.get("fill"):
            shown.setdefault(n["fill"].lower(), []).append(n.get("id"))
    problems = []
    for fill in sorted(used):
        if fill not in shown:
            problems.append("fill %s (%d node(s), first %s) has no entry in the colour key"
                            % (fill, len(used[fill]), used[fill][0]))
    for fill in sorted(shown):
        if len(shown[fill]) > 1:
            problems.append("fill %s has %d entries in the colour key (%s): one meaning per colour"
                            % (fill, len(shown[fill]), ", ".join(str(i) for i in shown[fill])))
    notes = ["key entry %s (%s) is used by no node" % (shown[f][0], f) for f in sorted(shown) if f not in used]
    return problems, notes


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    worst = 0
    for path in argv:
        try:
            with open(path, encoding="utf-8") as f:
                spec = json.load(f)
        except (OSError, ValueError) as e:
            print("NOT READ %s: %s" % (path, type(e).__name__))
            worst = 2
            continue
        problems, notes = check(spec)
        for p in problems:
            print("FAIL %s: %s" % (path, p))
        for n in notes:
            print("NOTE %s: %s" % (path, n))
        if not problems:
            print("OK %s" % path)
        worst = max(worst, 1 if problems else 0)
    return worst


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
