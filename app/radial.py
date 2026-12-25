"""Layout of the radial tree graph shown on the folder tree pages. Standard library only; templates/radial.html draws it.

The folder being looked at is in the middle, what is directly in it is on the first ring, and what is in those folders is on
the second. A folder with no folders inside it gets one ring of addresses. Angles are in degrees clockwise from the top."""
import math
from urllib.parse import unquote

RING1, RING2 = 190, 345        # radius of each ring
MAX1, MAX2 = 20, 6             # most entries on ring 1, and under each ring 1 folder, counting the "more" entry
MAXFLAT = 90                   # most entries when there is only one ring
MIN_WEIGHT = 3                 # a ring 1 entry gets at least this many places, so that ring 1 labels do not collide
ORDER = ("gone_after", "gone_unknown", "gone_before", "kept", "new_live", "new_gone")


def is_folder(rest):
    """Whether what is left of a path below a folder lies inside a further folder."""
    return ("/" in rest.strip("/")) or ("/" in rest and not rest.endswith("/"))


def new_node():
    return {"n": 0, "cats": {}, "folders": {}, "files": []}


def add(node, cat):
    node["n"] += 1
    node["cats"][cat] = node["cats"].get(cat, 0) + 1


def build(rows, prefix):
    """Group catalogue rows below `prefix` two folders deep."""
    root = new_node()
    for r in rows:
        rest = r["path"][len(prefix):]
        add(root, r["cat"])
        if not is_folder(rest):
            root["files"].append((rest, r))
            continue
        seg, rest = rest.split("/", 1)
        child = root["folders"].setdefault(seg, new_node())
        add(child, r["cat"])
        if not is_folder(rest):
            child["files"].append((rest, r))
            continue
        seg = rest.split("/", 1)[0]
        add(child["folders"].setdefault(seg, new_node()), r["cat"])
    return root


def entries(node, limit):
    """The folders (largest first) and then the addresses of a node, cut to `limit` with a final "more" entry."""
    out = [("folder", k, v) for k, v in sorted(node["folders"].items(), key=lambda kv: (-kv[1]["n"], kv[0].lower()))]
    out += [("file", k, r) for k, r in sorted(node["files"], key=lambda f: f[0].lower())]
    if len(out) <= limit:
        return out
    rest = out[limit - 1:]
    more = new_node()
    for kind, _, v in rest:
        if kind == "folder":
            more["n"] += v["n"]
            for c, n in v["cats"].items():
                more["cats"][c] = more["cats"].get(c, 0) + n
        else:
            add(more, v["cat"])
    return out[:limit - 1] + [("more", len(rest), more)]


def point(angle, radius):
    a = math.radians(angle)
    return round(radius * math.sin(a), 1), round(-radius * math.cos(a), 1)


def slices(cats, r):
    """Pie slices for a node: (category, SVG path or None for a whole circle)."""
    total = sum(cats.values())
    out, at = [], 0.0
    for c in ORDER:
        n = cats.get(c, 0)
        if not n:
            continue
        if n == total:
            return [(c, None)]
        # a small group stays visible: no slice is narrower than 8 degrees
        sweep = max(8.0, 360.0 * n / total)
        out.append((c, at, sweep))
        at += sweep
    scale = 360.0 / at
    paths, at = [], 0.0
    for c, _, sweep in out:
        end = at + sweep * scale
        x1, y1 = point(at, r)
        x2, y2 = point(end, r)
        paths.append((c, "M0 0L%s %sA%s %s 0 %d 1 %s %sZ" % (x1, y1, r, r, 1 if end - at > 180 else 0, x2, y2)))
        at = end
    return paths


def link(a0, r0, a1, r1):
    """A curve from a parent to a child that leaves and arrives along the radius."""
    mid = (r0 + r1) / 2
    return "M%s %sC%s %s %s %s %s %s" % (point(a0, r0) + point(a0, mid) + point(a1, mid) + point(a1, r1))


def short(name, limit):
    return name if len(name) <= limit else name[:limit - 1] + "…"


def layout(root):
    """(nodes, links) for the graph. Each node has angle, radius, size, label, label side and what it stands for."""
    first = entries(root, MAX1 if root["folders"] else MAXFLAT)
    if not first:
        return [], []
    flat = not root["folders"]
    kids = [entries(v, MAX2) if kind == "folder" else [] for kind, _, v in first]
    weights = [1 if flat else max(MIN_WEIGHT, len(k)) for k in kids]
    unit = 360.0 / sum(weights)
    top1 = max([v["n"] for kind, _, v in first if kind != "file"] or [1])
    top2 = max([v["n"] for k in kids for kind, _, v in k if kind != "file"] or [1])
    nodes, links = [], []

    def node(kind, name, v, angle, radius, top, path, inward, chars, parent=None):
        if kind == "file":
            cats, n, size = {v["cat"]: 1}, 1, 4.5
            full = unquote(name) or "(this folder)"
            label = short(full, chars)
        else:
            cats, n = v["cats"], v["n"]
            size = round(5 + 9 * math.sqrt(n / top), 1)
            if kind == "folder":
                full = "%s/ %s addresses" % (unquote(name), "{:,}".format(n))
                label = "%s/ %s" % (short(unquote(name), chars - 8), "{:,}".format(n))
            else:
                full = label = "+%s more" % "{:,}".format(name)
        # `full` names the entry in words: never cut short, and with its folder on the outer ring, so no two names are alike
        if parent is not None:
            full += " in %s/" % unquote(parent)
        if kind == "more":
            full += ", %s addresses" % "{:,}".format(n)
        left = angle > 180
        nodes.append({"kind": kind, "name": name, "n": n, "cats": cats, "path": path, "row": v if kind == "file" else None,
                      "x": point(angle, radius)[0], "y": point(angle, radius)[1], "r": size, "slices": slices(cats, size),
                      "label": label, "full": full, "angle": round(angle, 2), "inward": inward, "turn": round(angle - 90 if not left else angle + 90, 2),
                      "lx": round((-1 if left else 1) * (radius + (-size - 5 if inward else size + 5)), 1),
                      "anchor": "start" if left == inward else "end"})

    at = 0.0
    for (kind, name, v), sub, weight in zip(first, kids, weights):
        span = weight * unit
        mid = at + span / 2
        radius = RING2 if flat else RING1
        links.append(link(mid, 0, mid, radius))
        node(kind, name, v, mid, radius, top1, [name] if kind == "folder" else [], not flat, 30 if flat else 22)
        if sub:
            step = span / max(len(sub), 1)
            for i, (k2, n2, v2) in enumerate(sub):
                a = at + step * (i + 0.5)
                links.append(link(mid, RING1, a, RING2))
                # the "more" entry under a folder leads to that folder
                p = [name, n2] if k2 == "folder" else [name] if k2 == "more" else []
                node(k2, n2, v2, a, RING2, top2, p, False, 28, name)
        at += span
    return nodes, links
