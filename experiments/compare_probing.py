"""Compare separate chaining and linear probing across load factors."""

import csv
import random
from dataclasses import dataclass
from pathlib import Path

from src.hash_table import HashTable, LinearProbingHashTable


SEED = 2026
TRIALS = 10_000
TABLE_CAPACITY = 4093
TARGET_LOAD_FACTORS = tuple(step / 10 for step in range(1, 10))
CSV_PATH = Path(__file__).with_name("comparison_results.csv")
GRAPH_PATH = Path(__file__).with_name("comparison.svg")


@dataclass(frozen=True)
class Measurement:
    target_load_factor: float
    actual_load_factor: float
    data_structure: str
    search_type: str
    theoretical_cost: float
    measured_cost: float
    measurement_unit: str
    table_capacity: int
    entry_count: int


class _FixedCapacityHashTable(HashTable):
    def __init__(self):
        super().__init__()
        self._buckets = [None] * TABLE_CAPACITY

    def _resize(self):
        """Keep the chaining table capacity fixed for this experiment."""


def _new_key(rng, prefix):
    return f"{prefix}-{rng.getrandbits(128):032x}"


def _make_tables(keys):
    chaining_table = _FixedCapacityHashTable()
    linear_table = LinearProbingHashTable(
        initial_capacity=TABLE_CAPACITY,
        auto_resize=False,
    )

    for key in keys:
        chaining_table.put(key, key)
        linear_table.put(key, key)

    if chaining_table.capacity != TABLE_CAPACITY:
        raise AssertionError("Separate chaining table capacity changed")
    if linear_table.capacity != TABLE_CAPACITY:
        raise AssertionError("Linear probing table capacity changed")

    return chaining_table, linear_table


def _count_chain_nodes(table, key):
    node = table._buckets[table._index_for(key)]
    count = 0

    while node is not None:
        count += 1
        if node.key == key:
            return count, True
        node = node.next

    return count, False


def _count_linear_slots(table, key):
    start = table._index_for(key)

    for offset in range(table.capacity):
        index = (start + offset) % table.capacity
        slot = table._slots[index]

        if slot is None:
            return offset + 1, False
        if slot is not table._TOMBSTONE and slot[0] == key:
            return offset + 1, True

    return table.capacity, False


def _measure(table, queries, expected_to_find, data_structure):
    total_cost = 0

    for key in queries:
        if expected_to_find:
            if table.get(key) != key:
                raise AssertionError("Successful search returned wrong value")
        else:
            try:
                table.get(key)
            except KeyError:
                pass
            else:
                raise AssertionError("Generated unsuccessful-search key exists")

        if data_structure == "separate_chaining":
            cost, found = _count_chain_nodes(table, key)
        else:
            cost, found = _count_linear_slots(table, key)

        if found != expected_to_find:
            raise AssertionError("Probe counter disagrees with table lookup")
        total_cost += cost

    return total_cost / len(queries)


def _theoretical_cost(data_structure, search_type, load_factor):
    if data_structure == "separate_chaining":
        if search_type == "successful":
            return 1 + load_factor / 2
        return load_factor

    if search_type == "successful":
        return 0.5 * (1 + 1 / (1 - load_factor))
    return 0.5 * (1 + 1 / (1 - load_factor) ** 2)


def run_experiment():
    rng = random.Random(SEED)
    maximum_entries = round(TABLE_CAPACITY * TARGET_LOAD_FACTORS[-1])
    all_keys = [
        f"key-{index}-{rng.getrandbits(128):032x}"
        for index in range(maximum_entries)
    ]
    results = []

    for target_load in TARGET_LOAD_FACTORS:
        entry_count = round(TABLE_CAPACITY * target_load)
        keys = all_keys[:entry_count]
        chaining_table, linear_table = _make_tables(keys)
        actual_load = entry_count / TABLE_CAPACITY

        successful_queries = [
            keys[rng.randrange(entry_count)] for _ in range(TRIALS)
        ]
        unsuccessful_queries = [
            _new_key(rng, f"missing-{step}")
            for step in range(TRIALS)
        ]

        for data_structure, table, measurement_unit in (
            ("separate_chaining", chaining_table, "node_visits"),
            ("linear_probing", linear_table, "slot_probes"),
        ):
            for search_type, queries, expected_to_find in (
                ("successful", successful_queries, True),
                ("unsuccessful", unsuccessful_queries, False),
            ):
                measured_cost = _measure(
                    table,
                    queries,
                    expected_to_find,
                    data_structure,
                )
                results.append(
                    Measurement(
                        target_load_factor=target_load,
                        actual_load_factor=actual_load,
                        data_structure=data_structure,
                        search_type=search_type,
                        theoretical_cost=_theoretical_cost(
                            data_structure,
                            search_type,
                            actual_load,
                        ),
                        measured_cost=measured_cost,
                        measurement_unit=measurement_unit,
                        table_capacity=TABLE_CAPACITY,
                        entry_count=entry_count,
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
                "data_structure",
                "search_type",
                "theoretical_cost",
                "measured_cost",
                "measurement_unit",
                "table_capacity",
                "entry_count",
                "trials",
                "seed",
            )
        )
        for result in results:
            writer.writerow(
                (
                    f"{result.target_load_factor:.1f}",
                    f"{result.actual_load_factor:.6f}",
                    result.data_structure,
                    result.search_type,
                    f"{result.theoretical_cost:.6f}",
                    f"{result.measured_cost:.6f}",
                    result.measurement_unit,
                    result.table_capacity,
                    result.entry_count,
                    TRIALS,
                    SEED,
                )
            )


def _render_graph(results, output_path=GRAPH_PATH):
    width, height = 1100, 650
    panel_top, panel_bottom = 90, 510
    panel_lefts = (85, 595)
    panel_plot_width = 400
    plot_height = panel_bottom - panel_top
    x_min, x_max = TARGET_LOAD_FACTORS[0], TARGET_LOAD_FACTORS[-1]
    colors = {
        "separate_chaining": "#1769aa",
        "linear_probing": "#d1495b",
    }
    labels = {
        "separate_chaining": "Separate Chaining",
        "linear_probing": "Linear Probing",
    }
    elements = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        "<style>text{font-family:Arial,sans-serif;font-size:13px;fill:#222}"
        ".grid{stroke:#ddd;stroke-width:1}.axis{stroke:#333;stroke-width:1.5}"
        ".theory{stroke-dasharray:7 5;fill:none;stroke-width:2}"
        ".measured{fill:none;stroke-width:2.5}</style>",
        '<text x="550" y="30" text-anchor="middle" font-size="20">'
        "Hash-table search cost by load factor</text>",
    ]

    for panel_index, search_type in enumerate(("successful", "unsuccessful")):
        panel_left = panel_lefts[panel_index]
        panel_results = [
            result for result in results if result.search_type == search_type
        ]
        y_max = max(
            result.theoretical_cost
            for result in panel_results
        )
        y_max = max(
            y_max,
            max(result.measured_cost for result in panel_results),
        ) * 1.12

        def x_position(load_factor):
            return panel_left + (
                (load_factor - x_min) / (x_max - x_min) * panel_plot_width
            )

        def y_position(cost):
            return panel_top + (y_max - cost) / y_max * plot_height

        title = (
            "Successful searches"
            if search_type == "successful"
            else "Unsuccessful searches"
        )
        elements.append(
            f'<text x="{panel_left + panel_plot_width / 2:.1f}" y="65" '
            f'text-anchor="middle" font-size="16">{title}</text>'
        )

        for tick in range(6):
            cost = y_max * tick / 5
            y = y_position(cost)
            elements.append(
                f'<line class="grid" x1="{panel_left}" y1="{y:.1f}" '
                f'x2="{panel_left + panel_plot_width}" y2="{y:.1f}"/>'
            )
            elements.append(
                f'<text x="{panel_left - 10}" y="{y + 5:.1f}" '
                f'text-anchor="end">{cost:.1f}</text>'
            )

        for load in TARGET_LOAD_FACTORS:
            x = x_position(load)
            elements.append(
                f'<line class="grid" x1="{x:.1f}" y1="{panel_top}" '
                f'x2="{x:.1f}" y2="{panel_bottom}"/>'
            )
            elements.append(
                f'<text x="{x:.1f}" y="{panel_bottom + 20}" '
                f'text-anchor="middle">{load:.1f}</text>'
            )

        elements.extend(
            (
                f'<line class="axis" x1="{panel_left}" y1="{panel_top}" '
                f'x2="{panel_left}" y2="{panel_bottom}"/>',
                f'<line class="axis" x1="{panel_left}" y1="{panel_bottom}" '
                f'x2="{panel_left + panel_plot_width}" y2="{panel_bottom}"/>',
                f'<text x="{panel_left + panel_plot_width / 2:.1f}" '
                f'y="{panel_bottom + 43}" text-anchor="middle">Load factor</text>',
                f'<text x="{panel_left - 58}" '
                f'y="{panel_top + plot_height / 2:.1f}" text-anchor="middle" '
                f'transform="rotate(-90 {panel_left - 58} '
                f'{panel_top + plot_height / 2:.1f})">Average probes</text>',
            )
        )

        for data_structure in ("separate_chaining", "linear_probing"):
            for cost_type, style in (
                ("theoretical_cost", "theory"),
                ("measured_cost", "measured"),
            ):
                series = [
                    result
                    for result in panel_results
                    if result.data_structure == data_structure
                ]
                points = " ".join(
                    f"{x_position(result.target_load_factor):.1f},"
                    f"{y_position(getattr(result, cost_type)):.1f}"
                    for result in series
                )
                color = colors[data_structure]
                elements.append(
                    f'<polyline class="{style}" stroke="{color}" '
                    f'points="{points}"/>'
                )
                for result in series:
                    x = x_position(result.target_load_factor)
                    y = y_position(getattr(result, cost_type))
                    elements.append(
                        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.5" '
                        f'fill="{color}"/>'
                    )

    legend_items = (
        ("#1769aa", "theory", "Separate Chaining · theory"),
        ("#1769aa", "measured", "Separate Chaining · measured"),
        ("#d1495b", "theory", "Linear Probing · theory"),
        ("#d1495b", "measured", "Linear Probing · measured"),
    )
    for index, (color, style, label) in enumerate(legend_items):
        x = 120 + (index % 2) * 430
        y = 600 + (index // 2) * 22
        elements.append(
            f'<line class="{style}" stroke="{color}" x1="{x}" y1="{y}" '
            f'x2="{x + 35}" y2="{y}"/>'
        )
        elements.append(f'<text x="{x + 43}" y="{y + 5}">{label}</text>')

    elements.append("</svg>")
    output_path.write_text("\n".join(elements) + "\n", encoding="utf-8")


def main():
    results = run_experiment()
    _write_csv(results)
    _render_graph(results)

    print(f"Seed: {SEED}; trials per search type and load factor: {TRIALS}")
    print("Load | Data structure    | Search       | Theory  | Measured | Unit")
    for result in results:
        print(
            f"{result.target_load_factor:4.1f} | "
            f"{result.data_structure:18} | "
            f"{result.search_type:12} | "
            f"{result.theoretical_cost:7.3f} | "
            f"{result.measured_cost:8.3f} | {result.measurement_unit}"
        )
    print(f"Results written to {CSV_PATH}")
    print(f"Graph written to {GRAPH_PATH}")


if __name__ == "__main__":
    main()
