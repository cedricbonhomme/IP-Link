"""charts

Matplotlib charts shared by the csv_to_*, xml_to_* and object_to_html scripts.

Without a file name the chart is displayed in a window.
"""
import matplotlib.pyplot as plt


def top_destinations(destinations, limit=10):
    """Return the 'limit' most contacted IP as a list of (ip_dst, weight).

    Weights are converted to integers, since CSV and XML files provide strings.
    """
    liste = [(ip_dst, int(weight)) for ip_dst, weight in destinations]
    return sorted(liste, key=lambda x: (x[1], x[0]), reverse=True)[:limit]


def _render(fig, file_name):
    if file_name:
        fig.savefig(file_name, dpi=150)
    else:
        plt.show()
    plt.close(fig)


def bar_chart(title, labels, weights, file_name=None):
    """Create a histogram."""
    fig, ax = plt.subplots(layout="constrained")
    positions = range(len(labels))
    ax.bar(positions, weights, width=0.5, color="r")
    ax.set_xticks(positions)
    ax.set_xticklabels(labels, rotation=45 if max(map(len, labels)) > 2 else 0)
    ax.set_ylabel("weight")
    ax.set_title(title)
    _render(fig, file_name)


def pie_chart(title, labels, weights, file_name=None):
    """Create a pie chart."""
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.pie(weights, labels=labels, autopct="%1.0f%%")
    ax.set_title(title)
    _render(fig, file_name)
