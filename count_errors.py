def count_errors(events):
    """Return the number of ERROR events for each affected service."""
    counts = {}
    for event in events:
        if event["level"] == "ERROR":
            service = event["service"]
            counts[service] = counts.get(service, 0) + 1
    return counts


if __name__ == "__main__":
    events = [
        {"service": "payment", "level": "ERROR"},
        {"service": "checkout", "level": "INFO"},
        {"service": "payment", "level": "ERROR"},
        {"service": "checkout", "level": "ERROR"},
        {"service": "frontend", "level": "INFO"},
    ]

    result = count_errors(events)
    assert result == {"payment": 2, "checkout": 1}
    assert count_errors([]) == {}
    assert count_errors([{"service": "frontend", "level": "INFO"}]) == {}

    print(result)
