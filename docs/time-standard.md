# KAI256 Shared Time Standard

## Contract

KAI256 uses UTC as its canonical time standard for persisted event and observation timestamps.

- Persist timestamps as ISO-8601 with an explicit UTC offset: `YYYY-MM-DDTHH:MM:SS+00:00`.
- Accept input timestamps with an explicit numeric offset or the `Z` suffix.
- Convert accepted timestamps to UTC before storing, comparing, hashing, or exporting them.
- Reject timestamps without an offset. A naive local time is ambiguous and must never be silently labelled UTC.
- Do not invent a timestamp when the source time is unknown. Keep it unknown/absent instead.

## Shared implementation

Use `kai256_core/time_standard.py`:

- `parse_utc(value)` parses an explicit-offset timestamp and returns an aware UTC datetime.
- `normalize_utc(value)` returns the canonical ISO-8601 UTC string.
- `utc_now()` creates a current UTC timestamp for newly generated system events.
- `format_utc(value)` serializes an aware datetime in canonical UTC form.

## Example

`2026-12-10T12:00:00+02:00` is stored as `2026-12-10T10:00:00+00:00`.

`2026-12-10T10:00:00Z` is stored as `2026-12-10T10:00:00+00:00`.

`2026-12-10T10:00:00` is rejected because its timezone is unknown.

UTC is the common comparison basis; local time zones may be applied only at display/input boundaries and must not change the stored event instant.
