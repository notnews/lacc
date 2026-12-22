# Los Angeles television news captions

The UCLA Communication Studies Archive supplied time-coded television captions in several text formats. This repository provides a Parquet converter and coverage tables for a historical extract. The first and last dated rows in the historical export are January 3, 2005 and March 1, 2012. The collection includes stations in Los Angeles and national networks.

**Data access.** The [coverage tables](#coverage) are public. The original captions are not yet available for download or access requests. The [Zenodo draft](https://zenodo.org/uploads/25542940) is visible only to authorized contributors. See [UCLA NewsScape](https://bigdatasocialscience.ucla.edu/newsscape/) for information about UCLA's collection.

## Coverage

Two sources answer different questions. The folder inventory tells us whether a directory exists for a date. A separate count of the historical processed export tells us whether a row contains any text. Multiple rows may describe the same show on the same date. An empty row had blank text or the missing-value marker NA. These counts precede the selection of shows used in published research.

<!-- coverage -->
| Year | Calendar days | Day folders | Days with text | Rows | With text | Empty |
|---|---:|---:|---:|---:|---:|---:|
| 2005 | 365 | 360 | 359 | 3,416 | 3,334 | 82 |
| 2006 | 365 | 360 | 359 | 8,780 | 8,572 | 208 |
| 2007 | 365 | 365 | 365 | 24,300 | 24,175 | 125 |
| 2008 | 366 | 366 | 366 | 26,117 | 25,515 | 602 |
| 2009 | 365 | 365 | 365 | 26,662 | 26,065 | 597 |
| 2010 | 365 | 365 | 365 | 27,187 | 26,938 | 249 |
| 2011 | 365 | 365 | 365 | 28,884 | 26,550 | 2,334 |
| 2012 | 61 | 61 | 61 | 4,922 | 3,923 | 999 |
| Undated | 0 | 0 | 0 | 509 | 493 | 16 |
| Total | 2,617 | 2,607 | 2,605 | 150,777 | 145,565 | 5,212 |

| Channel label | First text | Last text | Days with text | Rows | With text | Empty |
|---|---|---|---:|---:|---:|---:|
| CNBC | 2007-10-14 | 2011-11-09 | 2 | 3 | 3 | 0 |
| CNN | 2006-09-28 | 2012-02-29 | 1,853 | 24,109 | 22,693 | 1,416 |
| CNN-Headline | 2007-10-04 | 2010-12-17 | 833 | 834 | 833 | 1 |
| CSPAN | 2007-02-04 | 2012-02-29 | 559 | 921 | 862 | 59 |
| CSPAN2 | 2009-02-11 | 2011-11-17 | 27 | 42 | 34 | 8 |
| CURRENT | 2011-06-23 | 2012-02-29 | 168 | 169 | 169 | 0 |
| ComedyCentral | 2006-10-02 | 2012-02-29 | 1,112 | 2,413 | 2,410 | 3 |
| FOXNEWS | 2006-09-29 | 2012-02-29 | 1,611 | 14,346 | 13,845 | 501 |
| HLN | 2010-12-20 | 2012-02-29 | 313 | 552 | 552 | 0 |
| KABC | 2005-01-09 | 2012-03-01 | 2,578 | 23,124 | 22,993 | 131 |
| KCAL | 2005-01-29 | 2012-02-29 | 1,485 | 4,275 | 4,271 | 4 |
| KCBS | 2005-01-09 | 2012-03-01 | 2,149 | 19,288 | 19,246 | 42 |
| KCET | 2005-10-12 | 2012-02-29 | 1,811 | 8,577 | 8,508 | 69 |
| KMEX | 2007-08-01 | 2012-02-29 | 1,638 | 6,609 | 6,096 | 513 |
| KNBC | 2005-01-10 | 2012-03-01 | 2,559 | 22,633 | 22,495 | 138 |
| KOCE | 2011-01-05 | 2012-03-01 | 274 | 917 | 720 | 197 |
| KTLA | 2006-09-28 | 2012-02-29 | 1,399 | 2,196 | 2,185 | 11 |
| KTTV | 2006-08-01 | 2006-08-19 | 18 | 33 | 32 | 1 |
| KTTV-FOX | 2005-01-09 | 2012-02-29 | 2,553 | 6,005 | 5,963 | 42 |
| MSNBC | 2006-09-28 | 2012-02-29 | 1,661 | 9,403 | 8,908 | 495 |
| Presidential | 2008-11-04 | 2008-11-04 | 1 | 193 | 122 | 71 |
| TV5 | — | — | 0 | 1,217 | 0 | 1,217 |
| TruTV | 2011-09-28 | 2011-10-03 | 4 | 22 | 22 | 0 |
| WWW | 2005-01-03 | 2012-02-29 | 1,907 | 2,896 | 2,603 | 293 |
<!-- /coverage -->

### What the gaps mean

On October 1, 2006, the export has no rows. The original KABC and KCBS files have 1,387 and 1,224 nonblank caption lines respectively. On January 8, 2005, the export also has no rows, but the KABC file has timing information and no caption lines. The raw sample found one July 1985 file with timestamps only. It falls outside the calendar.

Use [channel_day.parquet](coverage/channel_day.parquet) as the left side of a join on channel and day. It includes each of the 24 historical labels on every date from January 1, 2005 through March 1, 2012, plus two undated summary rows. The source_folder flag applies to the date across all channels. A zero can reflect a channel outside its collection window. Check the first and last dates in the table before calculating a channel rate.

[show_day.parquet](coverage/show_day.parquet) retains every observed dated show and flags a possible weekly slot when the same channel and show have text exactly seven days before and after. The middle date does not affect this flag. Among 114,523 such slots, 112,779 have text, 347 have empty rows only and 1,397 have no row. This check misses consecutive gaps and can flag holidays, schedule changes or preemptions. It cannot establish the number of episodes aired. The normalized labels are preserved as recorded, including channel aliases.

For example, these two CNN dates illustrate how to distinguish a missing row from missing text.

| Day | Show | With text | Empty |
|---|---|---:|---:|
| 2006-10-09 | YOURWORLDTODAY | 0 | 0 |
| 2006-10-12 | YOURWORLDTODAY | 0 | 1 |

## Convert originals

With [uv](https://docs.astral.sh/uv/) and a local directory of original UCLA text files, run

```sh
uv run lacc.py data/originals data/build
```

The converter reads every .txt file recursively. For large archives run one month at a time, with a different output directory for each month. Outputs use Zstandard compression. Readback checks run before the output directory appears. A failed run leaves a .partial directory for inspection. Choose a fresh destination when retrying.

- **recordings.parquet** has one row per relative source path, including recordings without caption events. It preserves the file bytes, SHA-256, UID, date, channel and program from the filename, and the TOP, LBT and DUR header values. Headers can disagree with filenames. Check decode_error and unparsed_cues before analysis.
- **cues.parquet** has one row per parsed CCO, CC1 or CC2 event. Each event retains its original text, tag and source line number. source_time preserves the digits in the timestamp without assigning a time zone. Order by line_no because timestamps can repeat. Blank events remain in cue_rows and are excluded from nonempty_cues.

Join on source_path within each build. Include the build identifier when combining months. Source filenames and UIDs may repeat across copies. Use a left join from recordings to keep files without dialogue. The processed coverage labels need a separate crosswalk to raw channel and program names.

## Reproduce the tables and run tests

```sh
uv run --with pyarrow python coverage_tables.py
uv run --with pyarrow python -m unittest
```

The committed Parquet tables contain counts only. The README is regenerated from those counts. The original inventory and processed export are not required for this step. The original export contained transformed word stems. It is no longer distributed or used as the caption source.
