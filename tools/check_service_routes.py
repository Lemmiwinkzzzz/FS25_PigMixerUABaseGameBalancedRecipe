"""Verify circuit destinations, mounts and wiring separation in the installable near mesh."""

import json
from collections import defaultdict
from itertools import combinations, pairwise

import numpy as np
from check_model_surfaces import ROOT, X, Y, Z, measure, unit


def segment_distance(a, b, c, d):
    u, v, w = b - a, d - c, a - c
    uu, vv, uv = u @ u, v @ v, u @ v
    uw, vw = u @ w, v @ w
    # Evaluate the four boundaries of the two unit intervals and their stationary point.
    pairs = [
        (0, np.clip(vw / vv, 0, 1)),
        (1, np.clip((vw + uv) / vv, 0, 1)),
        (np.clip(-uw / uu, 0, 1), 0),
        (np.clip((uv - uw) / uu, 0, 1), 1),
    ]
    det = uu * vv - uv**2
    if det > 1.0e-16:
        t, s = (uv * vw - vv * uw) / det, (uu * vw - uv * uw) / det
        if 0 <= t <= 1 and 0 <= s <= 1:
            pairs.append((t, s))
    return min(np.linalg.norm(w + t * u - s * v) for t, s in pairs)


def service_network(data):
    graph = defaultdict(set)
    ports, boxes, runs = data["ports"], data["boxes"], data["runs"]
    used = []
    for r in runs:
        path = np.array(r["metres"])
        owners = []
        for idx, step, key in ((0, 1, "from"), (-1, -2, "to")):
            name = r[key]
            used.append(name)
            port = ports[name]
            owner = port["owner"]
            owners.append(name if owner == "soil" else owner)
            axis = np.array(port["axis"])
            assert np.linalg.norm(path[idx] - port["tip"]) < 0.00001, name
            assert unit(path[step] - path[idx]) @ axis > 0.985, name
            if owner in boxes:
                box = boxes[owner]
                delta = np.array(port["point"]) - box["center"]
                half = np.array(box["size"]) / 2
                assert abs(delta @ axis - abs(axis) @ half) < 0.0001, name
                assert (
                    np.all(abs(delta) <= half + 0.0001) and axis @ box["cover"] < 0.9
                ), name
        a, b = owners
        graph[a].add(b)
        graph[b].add(a)
    assert len(used) == len(set(used)) and set(used) == set(ports), (
        "Unused or shared gland"
    )
    for name in ("mixer", "elevator", "gate", "recovery", "meter controls"):
        stub = "Buried " + name
        assert len(graph[stub]) == 1, stub
        graph["Store MCC"].add(stub)
        graph[stub].add("Store MCC")
    seen = set()
    pending = ["Store MCC"]
    while pending:
        node = pending.pop()
        if node not in seen:
            seen.add(node)
            pending.extend(graph[node] - seen)
    assert seen == set(graph)
    terminals = {n for n in seen if len(graph[n]) == 1}
    expected = {"Mixer drive " + str(i) for i in (1, 2, 3)}
    expected.update(
        (
            "Cross reclaim drive",
            "Raw recovery drive",
            "Takeaway drive",
            "Inclined return drive",
            "Loadout gate drive",
            "Elevator head drive",
            "Mixer knife actuator",
            "Distributor actuator",
            "Level sender 1",
            "Level sender 2",
            "Gate switch 0",
            "Gate switch 1",
            "Metering bus",
        )
    )
    assert expected == terminals, expected.symmetric_difference(terminals)
    for r in runs:
        if (
            ports[r["to"]]["owner"] in terminals
            and "drive" in ports[r["to"]]["owner"].lower()
        ):
            assert r["construction"] == "Flexible lead", r["to"]
    for a, b in combinations(runs, 2):
        p, q = np.array(a["metres"]), np.array(b["metres"])
        radius = (a["outside_mm"] + b["outside_mm"]) / 2000
        if np.any(p.min(0) > q.max(0) + radius + 0.001) or np.any(
            q.min(0) > p.max(0) + radius + 0.001
        ):
            continue
        margin = (
            min(
                segment_distance(c, d, e, f)
                for c, d in pairwise(p)
                for e, f in pairwise(q)
            )
            - radius
        )
        assert margin >= 0.001, (a["from"], b["from"], round(margin, 5))
    return len(terminals)


def attached(model, group, point, axis, tol=0.0014):
    # Begin just outside the expected surface to exclude adjacent fittings behind it.
    p = np.array(point)
    d = model.ray(group, (p + 0.004 * axis)[None], -axis)[0]
    return abs(d - 0.004) < tol


def check_mounts(model, data):
    count = 0
    for r in data["runs"]:
        points = np.array(r["metres"])
        starts = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
        supports = r["supports"]
        stations = [0.0, *[m["at"] for m in supports], starts[-1]]
        for i, span in enumerate(np.diff(stations)):
            limit = (
                1.05
                if r["construction"] == "Flexible lead"
                else (1.76 if r["outside_mm"] < 20 else 2.11)
            )
            if i == 0 or i == len(stations) - 2:
                limit = min(
                    limit, 1.05 if r["construction"] == "Flexible lead" else 0.93
                )
            assert span <= limit, (r["from"], round(span, 3), limit)
        for mount in supports:
            p, q, axis = (np.array(mount[k]) for k in ("point", "seat", "axis"))
            span = np.searchsorted(starts, mount["at"], side="right") - 1
            actual = points[span] + unit(points[span + 1] - points[span]) * (
                mount["at"] - starts[span]
            )
            assert np.linalg.norm(p - actual) < 0.0002, (r["from"], p)
            if mount["type"] == "P clip":
                n = unit(p - q)
                side = unit(np.cross(axis, n))
                rad = r["outside_mm"] / 2000
                carrier = mount["carrier"]
                assert any(
                    attached(model, carrier, q + sign * 0.011 * axis, n)
                    for sign in (-1, 1)
                ), (r["from"], "carrier", q)
                hk = p - n * (rad - 0.00412) + side * 0.019
                assert attached(model, "electricalServices", hk, n), (
                    r["from"],
                    "clip screw",
                    hk,
                )
                assert attached(
                    model, "electricalServices", p + n * (rad + 0.0015), n, 0.0024
                ), (r["from"], "strap", p)
            count += 1
    return count


def gate_clearance(model):
    # Translating a moving triangle along the full 640 mm stroke sweeps a convex
    # prism. Test every electrical triangle in its bounding box with separating axes.
    electrical = model.meshes["electricalServices"][0]
    low, high = electrical.min(1), electrical.max(1)
    for tri in model.meshes["slideBlade"][0]:
        prism = np.vstack([tri, tri + 0.64 * Y])
        possible = np.all((high >= prism.min(0)) & (low <= prism.max(0)), axis=1)
        edges = np.roll(tri, -1, axis=0) - tri
        moving_edges = np.vstack([edges, Y])
        fixed_axes = np.vstack([np.cross(edges[0], edges[1]), np.cross(edges, Y)])
        for fixed in electrical[possible]:
            other = np.roll(fixed, -1, axis=0) - fixed
            axes = np.vstack(
                [
                    fixed_axes,
                    np.cross(other[0], other[1]),
                    np.cross(moving_edges[:, None, :], other[None, :, :]).reshape(
                        -1, 3
                    ),
                ]
            )
            axes = unit(axes[np.linalg.norm(axes, axis=1) > 1.0e-10])
            span1, span2 = prism @ axes.T, fixed @ axes.T
            gap = np.maximum(span1.min(0) - span2.max(0), span2.min(0) - span1.max(0))
            assert np.any(gap > 0.00001), (
                model.name,
                "gate and electrical hardware",
                fixed.mean(0),
            )


def enclosure_clearance(data):
    # Check each full-diameter line against the fixed boxes, including unrelated
    # enclosures adjacent to a bend. Gland noses sit outside their owning enclosure.
    for row in data["runs"]:
        pts = np.array(row["metres"])
        radius = row["outside_mm"] / 2000
        for name, box in data["boxes"].items():
            centre, half = np.array(box["center"]), np.array(box["size"]) / 2
            lo, hi = centre - half - radius, centre + half + radius
            for a, b in pairwise(pts):
                v = b - a
                parallel = abs(v) < 1.0e-10
                if np.any(parallel & ((a < lo) | (a > hi))):
                    continue
                t1, t2 = (
                    (lo[~parallel] - a[~parallel]) / v[~parallel],
                    (hi[~parallel] - a[~parallel]) / v[~parallel],
                )
                if max(0.0, np.minimum(t1, t2).max()) <= min(
                    1.0, np.maximum(t1, t2).min()
                ):
                    raise AssertionError(
                        f"{row['from']} clips {name} between {a} and {b}"
                    )


def electrical_clearance(model, data):
    # Separate each installed pipe by connectivity. Leave adjacent wiring, cabinets,
    # brackets and every other run's clips in the ray scene.
    from check_conduits import sweep
    from check_model_surfaces import Surface

    tri, material = model.meshes["electricalServices"]
    vertices, corners = np.unique(
        tri.round(6).reshape(-1, 3), axis=0, return_inverse=True
    )
    corners = corners.reshape(-1, 3)
    parent = np.arange(len(vertices))

    def root(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b, c in corners:
        ra = root(a)
        for k in (b, c):
            parent[root(k)] = ra
    labels = np.array([root(i) for i in range(len(vertices))])
    ids = labels[corners[:, 0]]
    tests = 0
    for run in data["runs"]:
        if model.name not in run["visible_at"]:
            continue
        radius = run["outside_mm"] / 2000
        pts = np.array(run["metres"])
        ends = []
        for key, tip in (("from", pts[0]), ("to", pts[-1])):
            axis = np.array(data["ports"][run[key]]["axis"])
            v = vertices - tip
            mask = (abs(np.linalg.norm(v, axis=1) - radius) < 0.000015) & (
                abs(v @ axis) < 0.000015
            )
            ends.append(set(labels[mask]))
        common = ends[0] & ends[1]
        assert len(common) == 1, (
            model.name,
            run["from"],
            "glands on different pipes",
            common,
        )
        pipe = ids == next(iter(common))
        permitted = pipe.copy()
        for key in ("from", "to"):
            port = data["ports"][run[key]]
            if port["owner"] == "soil":
                continue
            axis = np.array(port["axis"])
            v = tri - port["point"]
            axial = v @ axis
            radial = np.linalg.norm(v - axial[:, :, None] * axis, axis=2)
            length = np.linalg.norm(np.subtract(port["tip"], port["point"]))
            permitted |= (
                (axial >= -0.0012)
                & (axial < length + 0.0002)
                & (radial < 1.75 * radius + 0.0001)
            ).all(1)
        for m in run["supports"]:
            p, q, axis = (np.array(m[k]) for k in ("point", "seat", "axis"))
            n = unit(p - q)
            v = tri - p
            near = (abs(v @ axis) < 0.0205) & (abs(v @ unit(np.cross(axis, n))) < 0.040)
            near &= (v @ n >= -np.linalg.norm(p - q) - 0.0002) & (
                v @ n < radius + 0.009
            )
            permitted |= near.all(1)
        subject = Surface.__new__(Surface)
        subject.name = model.name
        subject.cache = {}
        subject.meshes = {
            "fixedElectrical": (tri[~permitted], material[~permitted]),
            "electricalServices": (tri[pipe], material[pipe]),
        }
        axial, radial = sweep(subject, run)
        tests += axial + radial
    return tests


def main():
    data = json.loads((ROOT / "qa/conduit-routes.json").read_text())
    models = measure(ROOT / "FS25_PigMixerUABaseGameBalancedRecipe.zip")
    checks = 0
    for level in models:
        gate_clearance(level)
        checks += electrical_clearance(level, data)
    model = models[0]
    enclosure_clearance(data)
    terminals = service_network(data)
    clipped = check_mounts(model, data)
    # Each meter has its own physical bulkhead nipple between the actuator
    # and the enclosed control bus. Sample away from either enclosure.
    for x in np.linspace(-1.23, 5.83, 12):
        p = np.array([x, 6.906, 1.663])
        for d in (Z, -Z, X, -X):
            depth = model.ray("reclaim", p[None], d, front=False)[0]
            assert 0.011 < depth < 0.016, (x, depth)
    print(
        f"{len(data['runs'])} circuits, {len(data['ports'])} unique endpoints, {terminals} terminal devices or banks, {clipped} pipe supports and 12 bus connections verified with {checks:,} additional electrical clearance and section rays."
    )


if __name__ == "__main__":
    main()
