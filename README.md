# Anthem NY PPO URL Extractor

A streaming parser for Anthem's Transparency in Coverage index file that extracts machine-readable file URLs for **Anthem PPO plans in New York state**.

## Quick Start

```bash
# Install dependencies
pip install ijson

# Or with uv
uv pip install ijson

# Run the extractor
python serif.py
```

## Output

**7 unique URLs** from Empire BCBS (Anthem's NY affiliate):

```
https://empirebcbs.mrf.bcbs.com/2026-01_301_71A0_in-network-rates_01_of_02.json.gz
https://empirebcbs.mrf.bcbs.com/2026-01_301_71A0_in-network-rates_02_of_02.json.gz
https://empirebcbs.mrf.bcbs.com/2026-01_302_42B0_in-network-rates_1_of_3.json.gz
https://empirebcbs.mrf.bcbs.com/2026-01_302_42B0_in-network-rates_2_of_3.json.gz
https://empirebcbs.mrf.bcbs.com/2026-01_302_42B0_in-network-rates_3_of_3.json.gz
https://empirebcbs.mrf.bcbs.com/2026-01_800_72A0_in-network-rates_01_of_02.json.gz
https://empirebcbs.mrf.bcbs.com/2026-01_800_72A0_in-network-rates_02_of_02.json.gz
```

Results are written to `anthem_ny_ppo_urls.csv` and printed to stdout.

## Timing

| Metric | Value |
|--------|-------|
| **Development time** | ~2-3 hours |
| **Runtime** | ~3-5 minutes (streams 12GB file, processes 149k structures) |

## Problem

Anthem's index file (`2026-01-01_anthem_index.json.gz`) is ~12 GB compressed and contains URLs for all their in-network rate files nationwide. The challenge is identifying which URLs correspond specifically to **New York PPO** plans.

### The Description Field Problem

Many entries have generic descriptions like "In-Network Negotiated Rates Files" that don't indicate geographic region or plan type. This means we can't rely solely on the `description` field to identify NY PPO files.

## Approach

### Filtering Strategy

1. **Host filter**: Only include URLs from `empirebcbs.mrf.bcbs.com` (Empire BCBS = Anthem's NY subsidiary)
2. **Network code filter**: Match validated NY network codes in URL filenames

### Network Codes

| Code | Carrier | Region |
|------|---------|--------|
| `_71A0_` | Highmark BCBS | Western NY |
| `_72A0_` | Highmark BCBS | Northeastern NY |
| `_42B0_` | Excellus BCBS | Upstate NY |

These were validated using Anthem's EIN lookup tool to confirm they correspond to NY-based BCBS affiliates.

### Why Empire BCBS Only?

The same NY network rate files appear across 14 regional Anthem hosts (CO, CT, GA, etc.) due to BCBS reciprocity - NY PPO members can use providers in other states. However, the task asks for "Anthem's PPO in New York state" - meaning files **published by** Anthem's NY entity, not just files containing NY rates.

## URL Structure Analysis

```
https://empirebcbs.mrf.bcbs.com/2026-01_301_71A0_in-network-rates_01_of_02.json.gz
        ^^^^^^^^^               ^^^^^^^ ^^^ ^^^^                  ^^^^^^^^
        |                       |       |   |                     |
        Regional host           Date    |   Network code          Part X of Y
                                        |
                                        Plan code (301, 302, 800)
```

## Tradeoffs

| Decision | Tradeoff |
|----------|----------|
| **Empire BCBS only** | Higher precision (true NY files) vs lower recall (excludes reciprocity files) |
| **Network code matching** | Catches files with generic descriptions, but requires validation |
| **Streaming parser** | Low memory (~50MB) but slower than loading to a database for repeated queries |
| **No description-only filtering** | The description field was unreliable - most entries had generic text |

### Alternative Approaches Considered

1. **Description-only**: High precision but missed most files (generic descriptions)
2. **All hosts with NY codes**: 98 URLs but includes other states' copies (not "Anthem NY's files")
3. **Data lake approach**: Better for repeated queries but overkill for one-time extraction

## Performance: Why Streaming?

The index file is **~12 GB compressed** (~100+ GB uncompressed). Loading entirely into memory is impractical.

**Streaming approach** (`ijson` + `gzip`):
- Processes one `reporting_structure` item at a time
- Memory usage stays constant (~50MB) regardless of file size
- Streams directly from S3 - no local storage needed

```python
with urllib.request.urlopen(URL) as response:      # Stream from S3
    with gzip.GzipFile(fileobj=response) as gz:    # Decompress on-the-fly
        parser = ijson.items(gz, 'reporting_structure.item')  # Parse incrementally
        for item in parser:                        # Yield one item at a time
            # Process and discard
```

### Memory Comparison

| Approach | Memory Usage |
|----------|--------------|
| `json.load()` | ~100+ GB |
| Streaming + `ijson` | ~10-50 MB |

## Validation

Used Anthem's EIN lookup tool to verify results:
1. Captured sample EINs from employers referencing Empire BCBS files
2. Looked up EIN in Anthem's tool to see which MRF files are associated
3. Confirmed the NY network codes (71A0, 72A0, 42B0) appear in the lookup results

## Files

| File | Description |
|------|-------------|
| `serif.py` | Main extraction script |
| `pyproject.toml` | Python package configuration |
| `anthem_ny_ppo_urls.csv` | Output URL list |
| `README.md` | This file |

## Dependencies

- `ijson>=3.2.0` - Streaming JSON parser
- Python 3.8+ standard library (`gzip`, `urllib.request`, `csv`)
