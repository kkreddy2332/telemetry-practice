# Telemetry Practice

Small Python exercises for learning to work with service logs as I prepare to build TraceGraph RCA v1.

## Count errors by service

Each CSV row represents one log event. The script counts rows whose `level` is `ERROR` and prints a count for each affected service. It reads the file one row at a time using Python's standard library.

### Run

From the repository folder, run the bundled five-event sample:

```powershell
py count_errors.py
```

Expected output:

```text
{'payment': 2, 'checkout': 1}
```

To use your own UTF-8 CSV, include the headers `service` and `level` and pass its path:

```powershell
py count_errors.py "my logs.csv"
```

To get JSON output for use in another program, run:

```powershell
py count_errors.py --json
```

The sample produces `{"payment": 2, "checkout": 1}`. Each required header must
appear once. Extra named columns are allowed. A missing service or level in a
record produces an error with its line number.

Filter services to those with at least two errors:

```powershell
py count_errors.py --json --min-count 2
```

The sample produces `{"payment": 2}`. Records with surplus fields are rejected.

### Checks

Run the CSV validation, counting, and command-line tests:

```powershell
py -m unittest -v
```
