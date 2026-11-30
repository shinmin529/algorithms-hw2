"""Compare separate-chaining probe counts with theoretical expectations."""

import random
from dataclasses import dataclass
from pathlib import Path

from src.hash_table import HashTable


SEED = 2026
TRIALS = 10_000
TARGET_CAPACITY = 512
TARGET_LOAD_FACTORS = (0.125, 0.25, 0.5, 0.75)
GRAPH_PATH = Path(__file__).with_name("probe_costs.svg")


@dataclass(frozen=True)
class Measurement:
    load_factor: float
    theoretical_success: float
    measured_success: float
    theoretical_failure: float
    measured_failure: float


def _new_key(rng, prefix):
    return f"{prefix}-{rng.getrandbits(128):032x}"


def _make_table(keys):
    table = HashTable()
    for key in keys:
        table.put(key, key)

    filler_keys = []
    filler_id = 0
    while table.capacity < TARGET_CAPACITY:
        key = f"filler-{filler_id}"
        filler_id += 1
        table.put(key, key)
        filler_keys.append(key)

    for key in filler_keys:
        table.delete(key)

    return table


def _count_comparisons(table, key):
    index = table._index_for(key)
    node = table._buckets[index]
    comparisons = 0

    while node is not None:
        comparisons += 1
        if node.key == key:
            return comparisons
        node = node.next

    return comparisons


def _measure(table, keys, rng):
    successful_total = 0
    unsuccessful_total = 0

    for _ in range(TRIALS):
        key = keys[rng.randrange(len(keys))]
        table.get(key)
        successful_total += _count_comparisons(table, key)

        missing_key = _new_key(rng, "missing")
        try:
            table.get(missing_key)
        except KeyError:
            unsuccessful_total += _count_comparisons(table, missing_key)
        else:
            raise AssertionError("Generated unsuccessful-search key exists")

    return successful_total / TRIALS, unsuccessful_total / TRIALS


def run_experiment():
    rng = random.Random(SEED)
    all_keys = []
    while len(all_keys) < int(TARGET_CAPACITY * TARGET_LOAD_FACTORS[-1]):
        key = _new_key(rng, "key")
        if key not in all_keys:
            all_keys.append(key)

    results = []
    for target_load in TARGET_LOAD_FACTORS:
        entry_count = int(TARGET_CAPACITY * target_load)
        keys = all_keys[:entry_count]
        table = _make_table(keys)
        actual_load = table.size / table.capacity
        measured_success, measured_failure = _measure(table, keys, rng)

        results.append(
            Measurement(
                load_factor=actual_load,
                theoretical_success=1 + (table.size - 1) / (2 * table.capacity),
                measured_success=measured_success,
                theoretical_failure=table.size / table.capacity,
                measured_failure=measured_failure,
            )
        )

    return results


def _render_graph(results, output_path=GRAPH_PATH):
    width, height = 900, 560
    left, right, top, bottom = 90, 40, 45, 90
    plot_width = width - left - right
    plot_height = height - top - bottom
    x_max = 0.8
    values = [
        value
        for result in results
        for value in (
            result.theoretical_success,
            result.measured_success,
            result.theoretical_failure,
            result.measured_failure,
        )
    ]
    y_max = max(2.0, max(values) * 1.15)

    def x_position(load_factor):
        return left + load_factor / x_max * plot_width

    def y_position(cost):
        return top + (y_max - cost) / y_max * plot_height

    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>text{font-family:Arial,sans-serif;font-size:14px;fill:#222}"
        ".grid{stroke:#ddd;stroke-width:1}.axis{stroke:#333;stroke-width:1.5}"
        ".success{stroke:#1769aa;fill:#1769aa}.failure{stroke:#d1495b;fill:#d1495b}"
        ".theory{stroke-dasharray:7 5;fill:none;stroke-width:2}"
        ".measured{fill:none;stroke-width:2.5}</style>",
        '<text x="450" y="25" text-anchor="middle" font-size="18">Hash-table probe cost vs. load factor</text>',
    ]

    for tick in range(6):
        cost = y_max * tick / 5
        y = y_position(cost)
        elements.append(
            f'<line class="grid" x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}"/>'
        )
        elements.append(
            f'<text x="{left-12}" y="{y+5:.1f}" text-anchor="end">{cost:.2f}</text>'
        )

    for tick in range(5):
        load = x_max * tick / 4
        x = x_position(load)
        elements.append(
            f'<line class="grid" x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{height-bottom}"/>'
        )
        elements.append(
            f'<text x="{x:.1f}" y="{height-bottom+24}" text-anchor="middle">{load:.2f}</text>'
        )

    elements.extend(
        [
            f'<line class="axis" x1="{left}" y1="{top}" x2="{left}" y2="{height-bottom}"/>',
            f'<line class="axis" x1="{left}" y1="{height-bottom}" x2="{width-right}" y2="{height-bottom}"/>',
            f'<text x="{left + plot_width/2:.1f}" y="{height-18}" text-anchor="middle">Load factor (entries / buckets)</text>',
            f'<text x="22" y="{top + plot_height/2:.1f}" text-anchor="middle" transform="rotate(-90 22 {top + plot_height/2:.1f})">Average key comparisons</text>',
        ]
    )

    series = (
        ("theoretical_success", "success", "Successful · theory", True),
        ("measured_success", "success", "Successful · measured", False),
        ("theoretical_failure", "failure", "Unsuccessful · theory", True),
        ("measured_failure", "failure", "Unsuccessful · measured", False),
    )
    for attribute, color_class, label, dashed in series:
        points = " ".join(
            f"{x_position(result.load_factor):.1f},{y_position(getattr(result, attribute)):.1f}"
            for result in results
        )
        line_class = "theory" if dashed else "measured"
        elements.append(
            f'<polyline class="{color_class} {line_class}" points="{points}"/>'
        )
        for result in results:
            x = x_position(result.load_factor)
            y = y_position(getattr(result, attribute))
            elements.append(
                f'<circle class="{color_class}" cx="{x:.1f}" cy="{y:.1f}" r="4"/>'
            )

    legend_x, legend_y = left + 10, height - 58
    for index, (_, color_class, label, dashed) in enumerate(series):
        x = legend_x + (index % 2) * 360
        y = legend_y + (index // 2) * 22
        line_class = "theory" if dashed else "measured"
        elements.append(
            f'<line class="{color_class} {line_class}" x1="{x}" y1="{y}" x2="{x+32}" y2="{y}"/>'
        )
        elements.append(f'<text x="{x+40}" y="{y+5}">{label}</text>')

    elements.append("</svg>")
    output_path.write_text("\n".join(elements) + "\n", encoding="utf-8")


def main():
    results = run_experiment()
    _render_graph(results)

    print(f"Seed: {SEED}; trials per search type and load factor: {TRIALS}")
    print(
        "Load factor | Successful (theory / measured) "
        "| Unsuccessful (theory / measured)"
    )
    for result in results:
        print(
            f"{result.load_factor:11.3f} | "
            f"{result.theoretical_success:8.3f} / {result.measured_success:8.3f} | "
            f"{result.theoretical_failure:10.3f} / {result.measured_failure:8.3f}"
        )
    print(f"Graph written to {GRAPH_PATH}")


if __name__ == "__main__":
    main()
