import argparse
import csv
import json
from pathlib import Path


def count_errors(events):
    """Return the number of ERROR events for each affected service."""
    counts = {}
    for event in events:
        if event["level"] == "ERROR":
            service = event["service"]
            counts[service] = counts.get(service, 0) + 1
    return counts


def count_file(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source, strict=True)
        required = {"service", "level"}
        if not required.issubset(rows.fieldnames or []):
            raise ValueError("CSV must include the columns service and level")

        if any(rows.fieldnames.count(name) > 1 for name in required):
            raise ValueError("duplicate service or level column")

        def events():
            for row in rows:
                if None in row:
                    raise ValueError(f"unexpected extra fields on line {rows.line_num}")
                if not row["service"] or not row["level"]:
                    raise ValueError(f"missing service or level on line {rows.line_num}")
                yield row

        return count_errors(events())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Count ERROR log events by service.")
    parser.add_argument("csv_file", nargs="?", type=Path,
                        default=Path(__file__).with_name("events.csv"),
                        help="CSV input (default: bundled events.csv)")
    parser.add_argument("--json", action="store_true",
                        help="output counts as JSON")
    parser.add_argument("--min-count", type=int, default=1,
                        help="only show services with at least this many errors")
    args = parser.parse_args()
    if args.min_count < 1:
        parser.error("--min-count must be at least 1")
    try:
        counts = count_file(args.csv_file)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"Error: {error}\n")

    counts = {service: count for service, count in counts.items()
              if count >= args.min_count}
    print(json.dumps(counts) if args.json else counts)
