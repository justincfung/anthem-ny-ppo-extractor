import ijson
import gzip
import sys
import urllib.request
import csv

URL = "https://antm-pt-prod-dataz-nogbd-nophi-us-east1.s3.amazonaws.com/anthem/2026-01-01_anthem_index.json.gz"
OUTPUT_CSV = "anthem_ny_ppo_urls.csv"

def get_base_url(url):
    """Strip query params (AWS signatures) to deduplicate URLs."""
    return url.split('?')[0]

# Store unique base URLs
ny_ppo_urls = {}

# Network codes validated via Anthem EIN lookup as NY-related
# 71A0 - Highmark BCBS Western NY
# 72A0 - Highmark BCBS Northeastern NY
# 42B0 - Excellus BCBS Upstate NY
VALIDATED_NY_CODES = ['_71A0_', '_72A0_', '_42B0_']

# Empire BCBS is Anthem's New York affiliate
NY_HOST = 'empirebcbs.mrf.bcbs.com'

count = 0

print("Streaming index file...", file=sys.stderr)

try:
    with urllib.request.urlopen(URL) as response:
        with gzip.GzipFile(fileobj=response) as gz:
            parser = ijson.items(gz, 'reporting_structure.item')

            for item in parser:
                count += 1

                if count % 10000 == 0:
                    print(f"Processed {count:,} structures... Found {len(ny_ppo_urls)} unique URLs", file=sys.stderr)

                for file_obj in item.get('in_network_files', []):
                    location = file_obj.get('location', '')
                    base_url = get_base_url(location)

                    # Skip if already found or not from Empire BCBS
                    if base_url in ny_ppo_urls:
                        continue
                    if NY_HOST not in location:
                        continue

                    # Match validated NY network codes in URL
                    for code in VALIDATED_NY_CODES:
                        if code in location:
                            ny_ppo_urls[base_url] = location
                            break

except EOFError:
    print(f"[PARTIAL] Hit end after {count:,} entries", file=sys.stderr)

print(f"\nDone! Processed {count:,} structures", file=sys.stderr)
print(f"Found {len(ny_ppo_urls)} unique NY PPO URLs", file=sys.stderr)

# Write CSV output
with open(OUTPUT_CSV, 'w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['url'])
    for base_url in sorted(ny_ppo_urls.keys()):
        writer.writerow([base_url])

print(f"Written to {OUTPUT_CSV}", file=sys.stderr)

# Output URLs to stdout
for base_url in sorted(ny_ppo_urls.keys()):
    print(base_url)
