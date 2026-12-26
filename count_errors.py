import argparse
import csv
import json
import sys
from itertools import islice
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
        return count_csv(source)


def count_csv(source):
    rows = csv.reader(source, strict=True)

    def events():
        header = next(rows, [])
        required = {"service", "level"}
        if not required.issubset(header):
            raise ValueError("CSV must include the columns service and level")
        if any(header.count(name) > 1 for name in required):
            raise ValueError("duplicate service or level column")

        service_index, level_index = header.index("service"), header.index("level")
        for row in rows:
            if not row:
                continue
            if len(row) > len(header):
                raise ValueError(f"unexpected extra fields on line {rows.line_num}")
            if (len(row) <= max(service_index, level_index)
                    or not row[service_index].strip() or not row[level_index].strip()):
                raise ValueError(f"missing service or level on line {rows.line_num}")
            yield {"service": row[service_index], "level": row[level_index]}

    try:
        return count_errors(events())
    except csv.Error as error:
        raise ValueError(f"invalid CSV on line {rows.line_num}: {error}") from error


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Count ERROR log events by service.")
    parser.add_argument("csv_file", nargs="?",
                        default=Path(__file__).with_name("events.csv"),
                        help="CSV input, or - for stdin (default: bundled events.csv)")
    parser.add_argument("--json", action="store_true",
                        help="output counts as JSON")
    parser.add_argument("--min-count", type=int, default=1,
                        help="only show services with at least this many errors")
    parser.add_argument("--sort", choices=("count", "service"),
                        help="order by error count or service name")
    parser.add_argument("--top", type=int, metavar="N",
                        help="show at most N services (default order: highest count first)")
    args = parser.parse_args()
    if args.min_count < 1:
        parser.error("--min-count must be at least 1")
    if args.top is not None and args.top < 1:
        parser.error("--top must be at least 1")
    try:
        if args.csv_file == "-":
            sys.stdin.reconfigure(encoding="utf-8-sig", newline="")
            counts = count_csv(sys.stdin)
        else:
            counts = count_file(Path(args.csv_file))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")

    counts = {service: count for service, count in counts.items()
              if count >= args.min_count}
    order = args.sort or ("count" if args.top is not None else None)
    if order == "count":
        counts = dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))
    elif order == "service":
        counts = dict(sorted(counts.items()))
    if args.top is not None:
        counts = dict(islice(counts.items(), min(args.top, len(counts))))
    print(json.dumps(counts) if args.json else counts)
