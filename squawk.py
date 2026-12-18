import json, math, sys, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TARGET = "ad7897"      # FDX4527, airborne and squawking 7700
TILT = math.radians(32.6)  # bearing of the first long stroke


def km(a, b):
    return math.hypot((a["lon"] - b["lon"]) * 101, (a["lat"] - b["lat"]) * 111)


def load(path):
    rows = json.load(open(path))
    for r in rows:                       # some timestamps are in milliseconds
        if r["ts"] > 1e11:
            r["ts"] /= 1000
    rows.sort(key=lambda r: r["ts"])
    return rows


def clean(track):
    """Droping repeated timestamps"""
    for r in track[1:]:
        dt = r["ts"] - good[-1]["ts"]
        # 0.12 km/s is a little above the ~210 kt flown during the emergency
        if dt >= 1 and km(r, good[-1]) <= 0.12 * dt + 0.4:
            good.append(r)
    return good


def letters(track):
    """A return loop south-east of the drawing separates the letters."""
    groups = [[]]
    for r in track:
        if r["lon"] > -81.47 and r["lat"] < 24.622:
            if groups[-1]:
                groups.append([])
        else:
            groups[-1].append(r)
    return [g for g in groups if len(g) > 10]


def upright(r):
    x, y = (r["lon"] + 81.55) * 101, (r["lat"] - 24.68) * 111
    return (x * math.cos(TILT) - y * math.sin(TILT),
            x * math.sin(TILT) + y * math.cos(TILT))


def main(path):
    rows = load(path)
    emergency = [r for r in rows if r["hex"] == TARGET and r["squawk"] == "7700"]
    track = clean(emergency)
    groups = letters(track)
    print(f"{len(emergency)} emergency reports, {len(track)} after cleaning, {len(groups)} letters")

    fig, axes = plt.subplots(1, len(groups), figsize=(4 * len(groups), 4))
    for ax, g in zip(axes, groups):
        ax.plot(*zip(*map(upright, g)), lw=3)
        ax.set_aspect("equal"); ax.set_xlim(-18, 20); ax.set_ylim(-18, 20); ax.axis("off")
    fig.tight_layout(); fig.savefig("letters.png", dpi=100)

    planes = {}
    for r in rows:
        planes.setdefault(r["hex"], []).append(r)
    t0 = rows[0]["ts"]
    data = []
    for hx, tr in planes.items():
        tr = clean(tr)
        data.append({"id": hx, "cs": next((r["callsign"] for r in tr if r["callsign"]), hx),
                     "p": [[round(r["ts"] - t0), round(r["lon"], 4), round(r["lat"], 4),
                            int(r["squawk"] == "7700")] for r in tr]})
    spans = [[round(g[0]["ts"] - t0), round(g[-1]["ts"] - t0),
              [[round(v, 2) for v in upright(r)] for r in g]] for g in groups]
    page = pathlib.Path(__file__).with_name("template.html").read_text()
    blob = json.dumps({"planes": data, "letters": spans, "target": TARGET}, separators=(",", ":"))
    pathlib.Path("replay.html").write_text(page.replace("__DATA__", blob))


if __name__ == "__main__":
    main(sys.argv[1])
