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

### Checks

Run the tests for the bundled sample, empty input, INFO-only events, and a missing CSV column:

```powershell
py -m unittest -v
```
