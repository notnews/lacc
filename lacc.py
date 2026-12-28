# /// script
# requires-python = ">=3.11"
# dependencies = ["pyarrow>=17"]
# ///
"""Write the original UCLA files and their caption events to linked Parquet tables."""

import argparse
import hashlib
import re
from datetime import date, datetime
from pathlib import Path
from uuid import UUID

import pyarrow as pa
import pyarrow.parquet as pq

RECORDINGS = pa.schema(
    [
        ("source_path", pa.string()),
        ("sha256", pa.string()),
        ("uid", pa.string()),
        ("filename_date", pa.date32()),
        ("channel", pa.string()),
        ("program", pa.string()),
        ("top", pa.string()),
        ("local_start", pa.string()),
        ("duration_raw", pa.string()),
        ("cue_rows", pa.int32()),
        ("nonempty_cues", pa.int32()),
        ("unparsed_cues", pa.int32()),
        ("decode_error", pa.bool_()),
        ("raw_file", pa.binary()),
    ]
)
CUES = pa.schema(
    [
        ("source_path", pa.string()),
        ("line_no", pa.int32()),
        ("tag", pa.string()),
        ("source_time", pa.timestamp("us")),
        ("text", pa.string()),
    ]
)
TAGS = {"CCO", "CC1", "CC2"}
# str.splitlines() would treat form feeds inside caption text as new records.
LINE_END = re.compile(r"\r\n|\r|\n")


def timestamp(stamp):
    """Keep the digits of the source clock without inferring a time zone."""
    if not re.fullmatch(r"[0-9]{14}(?:\.[0-9]{1,6})?", stamp):
        raise ValueError("Invalid timestamp")
    fmt = "%Y%m%d%H%M%S" + (".%f" if "." in stamp else "")
    return datetime.strptime(stamp, fmt)


def parse(path, raw):
    """Retain the bytes of every input, including files without captions."""
    try:
        text = raw.decode("utf-8-sig")
        decode_error = False
    except UnicodeDecodeError:
        text = raw.decode("utf-8-sig", errors="replace")
        decode_error = True
    name = Path(path).stem
    try:
        day = date.fromisoformat(name[:10])
    except ValueError:
        day = None
    parts = name.split("_", 3)
    channel, program = parts[2:] if len(parts) == 4 else (None, None)
    uid = None
    headers = {}
    cues = []
    unparsed = 0
    for line_no, line in enumerate(LINE_END.split(text), 1):
        tag, _, value = line.partition("|")
        if tag == "UID" or line.startswith("% "):
            try:
                uid = str(UUID((value if tag == "UID" else line[2:]).strip()))
            except ValueError:
                continue
        elif tag in {"LBT", "DUR", "TOP"}:
            headers[tag] = value
        elif tag in TAGS:
            stamp, sep, payload = value.partition("|")
            try:
                when = timestamp(stamp)
            except ValueError:
                unparsed += 1
                continue
            if not sep:
                unparsed += 1
                continue
            cues.append(
                dict(
                    source_path=path,
                    line_no=line_no,
                    tag=tag,
                    source_time=when,
                    text=payload,
                )
            )
        elif re.fullmatch(r"CC.", tag):
            unparsed += 1
    return (
        dict(
            source_path=path,
            sha256=hashlib.sha256(raw).hexdigest(),
            uid=uid,
            filename_date=day,
            channel=channel,
            program=program,
            top=headers.get("TOP"),
            local_start=headers.get("LBT"),
            duration_raw=headers.get("DUR"),
            cue_rows=len(cues),
            nonempty_cues=sum(bool(c["text"].strip()) for c in cues),
            unparsed_cues=unparsed,
            decode_error=decode_error,
            raw_file=raw,
        ),
        cues,
    )


def verify(folder):
    """Check source checksums, cue payloads and line order after serialization."""

    def read(name):
        for batch in pq.ParquetFile(folder / name).iter_batches(batch_size=128):
            yield from batch.to_pylist()

    events = read("cues.parquet")
    previous = None
    for row in read("recordings.parquet"):
        key = row["source_path"]
        if previous is not None and key <= previous:
            raise ValueError(f"Unordered or duplicate key: {key}")
        previous = key
        raw = row["raw_file"]
        if hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError(f"Checksum mismatch: {key}")
        lines = LINE_END.split(raw.decode("utf-8-sig", errors="replace"))
        last = nonempty = 0
        for _ in range(row["cue_rows"]):
            cue = next(events, None)
            if not cue or cue["source_path"] != key or cue["line_no"] <= last:
                raise ValueError(f"Missing or unordered cue: {key}")
            last = cue["line_no"]
            tag, stamp, body = lines[last - 1].split("|", 2)
            if (tag, timestamp(stamp), body) != (
                cue["tag"],
                cue["source_time"],
                cue["text"],
            ):
                raise ValueError(f"Cue mismatch: {key}:{last}")
            nonempty += bool(body.strip())
        if nonempty != row["nonempty_cues"]:
            raise ValueError(f"Text count mismatch: {key}")
    if next(events, None) is not None:
        raise ValueError("Orphan cues")


def build(source, output):
    """Write a bounded batch at a time, then verify before renaming."""
    paths = sorted(
        source.rglob("*.txt"), key=lambda p: p.relative_to(source).as_posix()
    )
    if not paths:
        raise ValueError("No .txt files found")
    if output.exists():
        raise FileExistsError(output)
    tmp = output.with_name(output.name + ".partial")
    tmp.mkdir(parents=True)
    with (
        pq.ParquetWriter(
            tmp / "recordings.parquet",
            RECORDINGS,
            compression="zstd",
            use_dictionary=False,
        ) as rec,
        pq.ParquetWriter(
            tmp / "cues.parquet",
            CUES,
            compression="zstd",
            use_dictionary=["tag", "source_path"],
        ) as out,
    ):
        rows, events = [], []
        for p in paths:
            row, cues = parse(p.relative_to(source).as_posix(), p.read_bytes())
            rows.append(row)
            events.extend(cues)
            if len(events) >= 50000 or len(rows) >= 256 or p == paths[-1]:
                rec.write_table(pa.Table.from_pylist(rows, schema=RECORDINGS))
                if events:
                    out.write_table(pa.Table.from_pylist(events, schema=CUES))
                rows.clear()
                events.clear()
    verify(tmp)
    tmp.rename(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.source, args.output)
