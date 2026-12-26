"""Optional row/column layout. Preserve authored geometry and validate the result normally."""
from copy import deepcopy
from unicodedata import east_asian_width

from semantics import prepare_components


def width(text, size):
    return max((sum(size if east_asian_width(c) in "WFA" else .68*size for c in line)
                for line in text.splitlines()), default=0)


def bounds(node):
    return node["x"], node["y"], node["x"]+node["w"], node["y"]+node["h"]


def segments(points):
    for (x, y), (u, v) in zip(points, points[1:]):
        yield min(x, u), min(y, v), max(x, u), max(y, v)


def overlaps(a, b, pad=0):
    return all(a[i] < b[i+2]+pad and b[i] < a[i+2]+pad for i in (0, 1))


def candidates(a, b, outer):
    l, t, r, d = bounds(a)
    L, T, R, D = bounds(b)
    x, y, u, v = (l+r)/2, (t+d)/2, (L+R)/2, (T+D)/2
    if y != v:
        start, end = (d, T) if y < v else (t, D)
        gap = (start+end)/2
        if x == u:
            yield [[x,start],[u,end]]
        else:
            yield [[x,start],[x,gap],[u,gap],[u,end]]
            yield [[r if x<u else l,y],[u,y],[u,end]]
    if x != u:
        start, end = (r, L) if x < u else (l, R)
        gap = (start+end)/2
        if y == v:
            yield [[start,y],[end,v]]
        else:
            yield [[start,y],[gap,y],[gap,v],[end,v]]
            yield [[x,d if y<v else t],[x,v],[end,v]]
    if y != v:
        for side, end, channel in ((r,R,max(r,R)+48),(l,L,min(l,L)-48),(r,R,outer[2]+48),(l,L,outer[0]-48)):
            yield [[side,y],[channel,y],[channel,v],[end,v]]
    if x != u:
        for side, end, channel in ((d,D,max(d,D)+48),(t,T,min(t,T)-48),(d,D,outer[3]+48),(t,T,outer[1]-48)):
            yield [[x,side],[x,channel],[u,channel],[u,end]]


def arrange_bundles(spec, nodes, obstacles, used):
    """Share a clear channel between one hub and a row/column of peers."""
    if spec["type"] == "state-view":
        return
    groups = {}
    for edge in spec.get("edges", []):
        key = edge.get("bundle")
        if isinstance(key, str) and key:
            groups.setdefault(key, []).append(edge)
    # Try explicit groups first. Only reserve a new group when a clear route exists.
    inferred = []
    if spec.get("view") != "use-case":
        for direction in ("to", "from"):
            hubs = {}
            for edge in spec.get("edges", []):
                if not any(edge.get(k) for k in ("bundle", "label", "keepBends")) and edge.get("style", "normal") == "normal":
                    hubs.setdefault(edge[direction], []).append(edge)
            for members in hubs.values():
                if not 2 <= len(members) <= 3:
                    continue
                def semantics(edge):
                    return {k:v for k,v in edge.items() if k not in ("from","to","id","style","keepBends")}
                if any(semantics(e) != semantics(members[0]) for e in members):
                    continue
                if any(nodes[e[k]].get("shape","box") not in ("box","pill","store","queue")
                       for e in members for k in ("from","to")):
                    continue
                inferred.append((None, members))
    for key, edges in [*groups.items(), *inferred]:
        if len(edges) < 2 or any("points" in e for e in edges):
            continue
        join = len({e["to"] for e in edges}) == 1
        peers = [nodes[e["from" if join else "to"]] for e in edges]
        hub = nodes[edges[0]["to" if join else "from"]]
        if any(e["to" if join else "from"] != hub["id"] for e in edges):
            continue
        for axis in (0, 1):
            other = 1-axis
            boxes = [bounds(n) for n in peers]
            box = bounds(hub)
            if all(b[axis] >= box[axis+2]+50 for b in boxes):
                start, end = box[axis+2], min(b[axis] for b in boxes)
                side = axis
            elif all(b[axis+2] <= box[axis]-50 for b in boxes):
                start, end = box[axis], max(b[axis+2] for b in boxes)
                side = axis+2
            else:
                continue
            mid = (start+end)/2
            center = (box[other]+box[other+2])/2
            offsets = [(b[other]+b[other+2])/2 for b in boxes]
            if key is None and (len(set(offsets)) != len(offsets) or not min(offsets) <= center <= max(offsets)):
                continue
            # A simple T has at most one branch on each side and one straight ahead.
            if any(sum((v-center)*sign > 0 for v in offsets)>1 for sign in (-1,1)):
                continue
            paths = []
            for b, offset in zip(boxes, offsets):
                pts = [[start,center],[mid,center]]
                if offset != center:
                    pts.append([mid,offset])
                pts.append([b[side],offset])
                if axis:
                    pts = [p[::-1] for p in pts]
                paths.append(pts[::-1] if join else pts)
            parts = [s for path in paths for s in segments(path)]
            if any(overlaps(s,b) for b in obstacles for s in parts) or any(
                    overlaps(s,line,2) for line in used for s in parts):
                continue
            if key is None:
                key = f"auto-{len(groups)}"
                while key in groups:
                    key += "-"
                groups[key] = edges
                for edge in edges:
                    edge["bundle"] = key
            for e,path in zip(edges,paths):
                e["points"] = path
            used.extend(parts)
            break


def arrange(data):
    if data.get("type") not in {"flow-view","state-view","architecture-view"}:
        return data
    data = prepare_components(data)
    if not isinstance(data.get("layout"), dict) or "rows" not in data["layout"]:
        return data
    spec = deepcopy(data)
    rows = spec.pop("layout")["rows"]
    if not isinstance(rows, list) or not rows or any(not isinstance(row, list) or not row for row in rows):
        raise ValueError("layout.rows 需要非空二维节点 ID 数组，空位用 null")
    nodes = {n["id"]: n for n in spec["nodes"]}
    ids = [key for row in rows for key in row if key is not None]
    if any(not isinstance(key, str) for key in ids):
        raise ValueError("layout.rows 只接受字符串 ID 或 null")
    for edge in spec.get("edges", []):
        if edge.get("from") not in nodes or edge.get("to") not in nodes:
            raise ValueError(f"连线 {edge.get('from')} → {edge.get('to')} 需要引用已有节点")
    if not nodes or set(ids) != nodes.keys() or len(ids) != len(nodes) or len(ids) != len(spec["nodes"]):
        raise ValueError("layout.rows 必须恰好覆盖每个节点一次")
    automatic = {key for key,n in nodes.items() if not any(k in n for k in ("w","h","x","y"))
                 and n.get("shape","box") == "box"}
    for n in nodes.values():
        shape = n.get("shape", "box")
        n.setdefault("tone", "sand" if shape == "decision" else "blue")
        size = max(width(n["label"],18), width(n.get("note",""),13))
        w = max(160, min(420, round(size)+48))
        h = 68 + 28*int(bool(n.get("note"))) + 24*int(size>w-32 or "\n" in n["label"])
        if shape == "subprocess":
            w += 26
        if shape == "document":
            h += 20
        if shape == "folder":
            h += 12
        if shape == "decision":
            w, h = round(w*1.45), h+40
        if shape in ("initial","final"):
            w = h = 32
        n.setdefault("w", w)
        n.setdefault("h", h)
        n.setdefault("keepPosition", True)
    widths = [max((nodes[row[i]]["w"] for row in rows if i<len(row) and row[i] is not None), default=0)
              for i in range(max(map(len,rows)))]
    label_gap = max((width(edge.get("label") or "", 14)+36 for edge in spec.get("edges", [])
                     if "points" not in edge), default=0)
    y = 80
    for row in rows:
        h = max((nodes[key]["h"] for key in row if key is not None), default=0)
        x = 80
        for key, w in zip(row, widths):
            if key is not None:
                n = nodes[key]
                if key in automatic:
                    n.update(w=w, h=h)
                n.setdefault("x", x+(w-n["w"])/2)
                n.setdefault("y", y+(h-n["h"])/2)
            x += w + max(128, min(320, label_gap))
        y += h + 112
    obstacles = [bounds(n) for n in nodes.values()]
    outer = [fn(values) for fn, values in zip((min,min,max,max),zip(*obstacles))]
    for g in spec.get("groups", []):
        if "members" in g:
            if not isinstance(g["members"], list) or any(key not in nodes for key in g["members"]):
                raise ValueError(f"{g.get('id')}.members 需要已有节点 ID 数组")
            boxes = [bounds(nodes[key]) for key in g["members"]]
            if not boxes:
                raise ValueError("分组 members 需要节点 ID")
            l,t,r,d = [fn(values) for fn, values in zip((min,min,max,max),zip(*boxes))]
            for k,value in zip(("x","y","w","h"), (l-24,t-58,r-l+48,d-t+82)):
                g.setdefault(k,value)
            g.setdefault("style","header")
            g.setdefault("tone","gray")
        if g.get("label"):
            obstacles.append((g["x"],g["y"],g["x"]+width(g["label"],17)+25,g["y"]+37))
    used = [s for e in spec.get("edges",[]) if "points" in e for s in segments(e["points"])]
    arrange_bundles(spec, nodes, obstacles, used)
    # Reserve direct center ports before diagonal branches, preserving semantic order.
    def priority(edge):
        a,b = nodes[edge["from"]], nodes[edge["to"]]
        return all(a[k]+a[s]/2 != b[k]+b[s]/2 for k,s in (("x","w"),("y","h")))

    for e in sorted(spec.get("edges",[]),key=priority):
        e.setdefault("style","normal")
        if "points" not in e:
            a, b = nodes[e["from"]], nodes[e["to"]]
            for path in candidates(a,b,outer):
                parts = list(segments(path))
                if any(max(s[2]-s[0],s[3]-s[1]) < 18 for s in parts):
                    continue
                if any(overlaps(s, box) for s in parts for box in obstacles):
                    continue
                if any(overlaps(s, line, 2) for s in parts for line in used):
                    continue
                e["points"] = path
                used.extend(parts)
                break
            else:
                raise ValueError(f"{a['id']} → {b['id']} 无安全通道，请调整行列或指定 points")
        if e.get("label") and "labelAt" not in e:
            l,t,r,d = max(segments(e["points"]),key=lambda s:s[2]-s[0]+s[3]-s[1])
            e["labelAt"] = [(l+r)/2,(t+d)/2-10] if t==d else [l+width(e["label"],13)/2+10,(t+d)/2+4]
    return spec
