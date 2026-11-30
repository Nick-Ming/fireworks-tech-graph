"""Tests for colour_key_check.py. Run after any change: py -I test_colour_key_check.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import colour_key_check as m  # noqa: E402

fails = []


def check(name, got, want):
    if got != want:
        fails.append(name)
        print("FAIL %s\n   got  %r\n   want %r" % (name, got, want))


def node(i, x, y, fill=None):
    n = {"id": i, "kind": "rect", "x": x, "y": y, "width": 80, "height": 40, "label": i}
    if fill:
        n["fill"] = fill
    return n


KEY = {"id": "key", "label": "Colour key", "x": 0, "y": 500, "width": 900, "height": 100}
BODY = [node("a", 10, 10, "#ecfdf5"), node("b", 110, 10, "#FFF7ED"), node("c", 210, 10), node("d", 310, 10, "#ecfdf5")]

check("one fill needs no key", m.check({"nodes": [node("a", 1, 1, "#ecfdf5"), node("b", 9, 9)]})[0], [])
check("no fill needs no key", m.check({"nodes": [node("a", 1, 1)]})[0], [])
p, _ = m.check({"nodes": BODY})
check("two fills and no key container", len(p), 1)
check("message names the missing key", "no colour key container" in p[0], True)

good = {"containers": [KEY], "nodes": BODY + [node("k1", 10, 520, "#ecfdf5"), node("k2", 200, 520, "#fff7ed")]}
check("each fill once in the key passes, case ignored", m.check(good), ([], []))

missing = {"containers": [KEY], "nodes": BODY + [node("k1", 10, 520, "#ecfdf5")]}
p, _ = m.check(missing)
check("a fill with no key entry fails", [x.split(" (")[0] for x in p], ["fill #fff7ed"])

twice = {"containers": [KEY], "nodes": good["nodes"] + [node("k3", 400, 520, "#ecfdf5")]}
p, _ = m.check(twice)
check("a fill with two key entries fails", len(p) == 1 and "one meaning per colour" in p[0], True)

spare = {"containers": [KEY], "nodes": good["nodes"] + [node("k9", 600, 520, "#eff6ff")]}
check("an unused key entry is a note, not a failure", m.check(spare), ([], ["key entry k9 (#eff6ff) is used by no node"]))

labelled = {"containers": [dict(KEY, id="legend2", label="Colour key: one meaning per colour")], "nodes": good["nodes"]}
check("the key is found by its label too", m.check(labelled)[0], [])

for other_id, other_label in (("keycloak", "Keycloak"), ("secrets", "API keys"), ("col1", "Key services")):
    lookalike = {"containers": [dict(KEY, id=other_id, label=other_label)], "nodes": good["nodes"]}
    check("a container named %r is not a colour key" % other_label, len(m.check(lookalike)[0]), 1)

check("unreadable spec exits 2", m.main([os.path.join(os.path.dirname(__file__), "no-such-spec.json")]), 2)

print("FAILED: %d" % len(fails) if fails else "ALL OK")
sys.exit(1 if fails else 0)
