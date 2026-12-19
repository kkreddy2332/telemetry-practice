# Telemetry Practice

Small Python exercises for learning to work with service logs as I prepare to build TraceGraph RCA v1.

## Count errors by service

`count_errors.py` reads five sample log events defined in the script. Each event has a service name and a log level. The script counts `ERROR` events for each service and prints only services with at least one error.

### Run

From the repository folder, run:

```powershell
py count_errors.py
```

### Expected output

```text
{'payment': 2, 'checkout': 1}
```

### Checks

The script uses three assertions to verify that it counts repeated errors correctly, returns an empty dictionary for empty input, and returns an empty dictionary when all events have level `INFO`.
