"""Build daily display tables and the calendar from aggregate counts only."""

from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "coverage"
FIRST = date(2005, 1, 1)
LAST = date(2012, 3, 1)


def aggregate(export, folders):
    """Count the legacy data without retaining any text or private identifiers."""
    groups = Counter()
    for row in pq.read_table(
        export, columns=["channel_reg", "air_date", "text_empty"]
    ).to_pylist():
        groups[row["channel_reg"], row["air_date"], row["text_empty"]] += 1
    days = {
        d
        for d in pq.read_table(folders, columns=["day"])["day"].to_pylist()
        if d and FIRST <= d <= LAST
    }
    labels = sorted({k[0] for k in groups})
    entries = []
    for i in range((LAST - FIRST).days + 1):
        d = FIRST + timedelta(days=i)
        for label in labels:
            entries.append(
                dict(
                    day=d,
                    channel=label,
                    source_folder=d in days,
                    with_text=groups[label, d, False],
                    empty=groups[label, d, True],
                )
            )
    for label in labels:
        if groups[label, None, False] + groups[label, None, True]:
            entries.append(
                dict(
                    day=None,
                    channel=label,
                    source_folder=None,
                    with_text=groups[label, None, False],
                    empty=groups[label, None, True],
                )
            )
    if sum(r["with_text"] + r["empty"] for r in entries) != sum(groups.values()):
        raise ValueError("Rows outside the calendar")
    pq.write_table(
        pa.Table.from_pylist(entries), OUT / "channel_day.parquet", compression="zstd"
    )


def summarize(rows):
    days = {r["day"] for r in rows if r["day"]}
    folders = {r["day"] for r in rows if r["source_folder"]}
    represented = {r["day"] for r in rows if r["day"] and r["with_text"]}
    text = sum(r["with_text"] for r in rows)
    empty = sum(r["empty"] for r in rows)
    return len(days), len(folders), len(represented), text + empty, text, empty


def report():
    records = pq.read_table(OUT / "channel_day.parquet").to_pylist()
    total = summarize(records)
    if total != (2617, 2607, 2605, 150777, 145565, 5212):
        raise ValueError(total)
    lines = [
        "| Year | Calendar days | Day folders | Days with text | "
        "Rows | With text | Empty |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for year in range(FIRST.year, LAST.year + 1):
        values = summarize([r for r in records if r["day"] and r["day"].year == year])
        lines.append(f"| {year} | " + " | ".join(f"{x:,}" for x in values) + " |")
    missing = summarize([r for r in records if not r["day"]])
    for name, vals in [("Undated", missing), ("Total", total)]:
        lines.append(f"| {name} | " + " | ".join(f"{x:,}" for x in vals) + " |")
    lines += [
        "",
        "| Channel label | First text | Last text | Days with text | "
        "Rows | With text | Empty |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for label in sorted({r["channel"] for r in records}):
        subset = [r for r in records if r["channel"] == label]
        dates = [r["day"] for r in subset if r["with_text"] and r["day"]]
        values = summarize(subset)[2:]
        lines.append(
            f"| {label} | {min(dates, default='—')} | {max(dates, default='—')} | "
            + " | ".join(f"{x:,}" for x in values)
            + " |"
        )
    return "\n".join(lines)


def show_days(export):
    """Retain observed labels and flag single-week gaps bracketed by text."""
    groups = Counter()
    for r in pq.read_table(
        export, columns=["air_date", "channel_reg", "show_reg", "text_empty"]
    ).to_pylist():
        if r["air_date"]:
            groups[
                (r["air_date"], r["channel_reg"], r["show_reg"]), r["text_empty"]
            ] += 1
    keys = {key for key, _ in groups}
    week = timedelta(days=7)
    bracketed = {
        (d + week, c, s)
        for (d, c, s), empty in groups
        if not empty and groups[(d + 2 * week, c, s), False]
    }
    entries = []
    for key in sorted(keys | bracketed):
        day, channel, show = key
        entries.append(
            dict(
                day=day,
                channel=channel,
                show=show,
                bracketed=key in bracketed,
                with_text=groups[key, False],
                empty=groups[key, True],
            )
        )
    pq.write_table(
        pa.Table.from_pylist(entries), OUT / "show_day.parquet", compression="zstd"
    )


if __name__ == "__main__":
    readme = ROOT / "README.md"
    start, end = "<!-- coverage -->", "<!-- /coverage -->"
    before, remaining = readme.read_text().split(start)
    _, after = remaining.split(end)
    readme.write_text(before + start + "\n" + report() + "\n" + end + after)
