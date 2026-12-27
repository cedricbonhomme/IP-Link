"""Charts drawn with matplotlib. Without a path they are displayed in a window."""

from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.colors import LogNorm
from matplotlib.figure import Figure

from ip_link.packets import Links

COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
OTHER = "#c2c2c2"
SEQUENTIAL = LinearSegmentedColormap.from_list(
    "blue", ["#b6d5f8", "#257de0", "#0e3d7e"]
)


def _render(figure: Figure, path: Path | None) -> None:
    if path:
        figure.savefig(path, dpi=150)
    else:
        plt.show()
    plt.close(figure)


def histogram(title: str, counts: Counter, top: int, path: Path | None) -> None:
    """Draw the most contacted addresses."""
    names, values = zip(*counts.most_common(top))
    figure, axes = plt.subplots(
        figsize=(8, 1.5 + 0.4 * len(names)), layout="constrained"
    )
    bars = axes.barh(names, values, height=0.6, color=COLORS[0])
    axes.bar_label(bars, padding=4)
    axes.invert_yaxis()
    axes.set_xlabel("packets")
    axes.set_title(title)
    axes.spines[["top", "right"]].set_visible(False)
    _render(figure, path)


def pie_chart(title: str, counts: Counter, top: int, path: Path | None) -> None:
    """Draw the share of the most contacted addresses among all of them."""
    found = counts.most_common(top)
    colors = [COLORS[i % len(COLORS)] for i in range(len(found))]
    rest = counts.total() - sum(value for _, value in found)
    if rest:
        found.append(("other", rest))
        colors.append(OTHER)
    names, values = zip(*found)
    figure, axes = plt.subplots(figsize=(7, 6), layout="constrained")
    axes.pie(
        values,
        labels=names,
        colors=colors,
        autopct="%1.0f%%",
        pctdistance=0.8,
        startangle=90,
        counterclock=False,
        wedgeprops={"edgecolor": "white", "linewidth": 2},
    )
    axes.set_title(title)
    _render(figure, path)


def scatterplot(links: Links, path: Path | None) -> None:
    """Draw a point for each source and destination, colored by number of packets."""
    sources = {name: i for i, name in enumerate(links)}
    targets: dict[str, int] = {}
    x, y, values = [], [], []
    for src, destinations in links.items():
        for dst, count in destinations.items():
            x.append(targets.setdefault(dst, len(targets)))
            y.append(sources[src])
            values.append(count)
    # large captures would otherwise exceed the size supported by the PNG renderer
    size = (min(4 + 0.25 * len(targets), 60), min(3 + 0.25 * len(sources), 60))
    figure, axes = plt.subplots(figsize=size, layout="constrained")
    points = axes.scatter(
        x,
        y,
        c=values,
        s=60,
        cmap=SEQUENTIAL,
        norm=LogNorm(1, max(2, *values)),
        zorder=2,
    )
    figure.colorbar(points, label="packets")
    axes.set_xticks(range(len(targets)), targets, rotation=90)
    axes.set_yticks(range(len(sources)), sources)
    axes.set_xlabel("destination")
    axes.set_ylabel("source")
    axes.grid(color="#e7e7e7", linewidth=0.5)
    _render(figure, path)
