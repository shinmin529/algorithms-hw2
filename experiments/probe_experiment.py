"""Compare separate-chaining probe counts with theoretical expectations."""

import csv
import random
from dataclasses import dataclass
from pathlib import Path

from src.hash_table import HashTable


SEED = 2026
TRIALS = 10_000
BUCKET_COUNT = 4093
TARGET_LOAD_FACTORS = (0.25, 0.5, 0.75, 1, 1.5, 2, 3, 4)
CSV_PATH = Path(__file__).with_name("results.csv")
GRAPH_PATH = Path(__file__).with_name("probe_costs.svg")


@dataclass(frozen=True)
class Measurement:
    target_load_factor: float
    load_factor: float
    entry_count: int
    table_size: int
    theoretical_success: float
    measured_success: float
    theoretical_failure: float
    measured_failure: float


class _FixedCapacityHashTable(HashTable):
    def __init__(self):
        super().__init__()
        self._buckets = [None] * BUCKET_COUNT

    def _resize(self):
        """Keep the bucket count fixed for this experiment."""


def _new_key(rng, prefix):
    return f"{prefix}-{rng.getrandbits(128):032x}"


def _make_table(keys):
    table = _FixedCapacityHashTable()
    for key in keys:
        table.put(key, key)

    if table.capacity != BUCKET_COUNT:
        raise AssertionError("Experiment table capacity changed")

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
    maximum_entries = round(BUCKET_COUNT * TARGET_LOAD_FACTORS[-1])
    all_keys = [
        f"key-{index}-{rng.getrandbits(128):032x}"
        for index in range(maximum_entries)
    ]

    results = []
    for target_load in TARGET_LOAD_FACTORS:
        entry_count = round(BUCKET_COUNT * target_load)
        keys = all_keys[:entry_count]
        table = _make_table(keys)
        actual_load = table.size / table.capacity
        measured_success, measured_failure = _measure(table, keys, rng)

        results.append(
            Measurement(
                target_load_factor=target_load,
                load_factor=actual_load,
                entry_count=table.size,
                table_size=table.capacity,
                theoretical_success=1 + actual_load / 2,
                measured_success=measured_success,
                theoretical_failure=actual_load,
                measured_failure=measured_failure,
            )
        )

    return results


def _write_csv(results, output_path=CSV_PATH):
    with output_path.open("w", newline="", encoding="utf-8") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(
            (
                "target_load_factor",
                "actual_load_factor",
                "table_size",
                "entry_count",
                "theoretical_success",
                "measured_success",
                "theoretical_failure",
                "measured_failure",
            )
        )
        for result in results:
            writer.writerow(
                (
                    result.target_load_factor,
                    f"{result.load_factor:.6f}",
                    result.table_size,
                    result.entry_count,
                    f"{result.theoretical_success:.6f}",
                    f"{result.measured_success:.6f}",
                    f"{result.theoretical_failure:.6f}",
                    f"{result.measured_failure:.6f}",
                )
            )


def _render_graph(results, output_path=GRAPH_PATH):
    width, height = 900, 560
    left, right, top, bottom = 90, 40, 45, 90
    plot_width = width - left - right
    plot_height = height - top - bottom
    x_min = TARGET_LOAD_FACTORS[0]
    x_max = TARGET_LOAD_FACTORS[-1]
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
        return left + (load_factor - x_min) / (x_max - x_min) * plot_width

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

    for load in (0.25, 1, 2, 3, 4):
        x = x_position(load)
        elements.append(
            f'<line class="grid" x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{height-bottom}"/>'
        )
        elements.append(
            f'<text x="{x:.1f}" y="{height-bottom+24}" text-anchor="middle">{load:g}</text>'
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
    _write_csv(results)
    _render_graph(results)

    print(f"Seed: {SEED}; trials per search type and load factor: {TRIALS}")
    print("Target α | Actual α | Entries | Success (theory / measured) | Failure (theory / measured)")
    for result in results:
        print(
            f"{result.target_load_factor:8g} | {result.load_factor:8.4f} | "
            f"{result.entry_count:7d} | "
            f"{result.theoretical_success:8.3f} / {result.measured_success:8.3f} | "
            f"{result.theoretical_failure:8.3f} / {result.measured_failure:8.3f}"
        )
    print(f"Results written to {CSV_PATH}")
    print(f"Graph written to {GRAPH_PATH}")


if __name__ == "__main__":
    main()
