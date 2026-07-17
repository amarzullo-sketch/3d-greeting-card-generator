import csv
import os
import argparse
import requests

INPUT_DIR = "input"
CSV_FILE = os.environ.get("CARDS_CSV", "cards.csv")

os.makedirs(INPUT_DIR, exist_ok=True)


def download_image(url, path, refresh=False):
    if not url or not url.strip():
        print(f"Skipping blank URL for {path}")
        return "blank"

    if os.path.exists(path) and not refresh:
        print(f"Skipping existing file: {path}")
        return "skipped"

    print(f"Downloading: {url}")
    response = requests.get(
        url,
        timeout=20,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    with open(path, "wb") as f:
        f.write(response.content)

    print(f"Saved to: {path}")
    return "downloaded"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Re-download files even if they already exist"
    )
    args = parser.parse_args()

    downloaded = 0
    skipped = 0
    blank = 0
    errors = 0
    rows_processed = 0

    with open(CSV_FILE, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)

        for row_number, row in enumerate(reader, start=2):
            output_name = (row.get("output_filename") or "").strip()

            if not output_name:
                print(f"Row {row_number}: missing output_filename, skipping")
                errors += 1
                continue

            rows_processed += 1

            front_path = os.path.join(INPUT_DIR, f"{output_name}_front.png")
            top_path = os.path.join(INPUT_DIR, f"{output_name}_top.png")
            bottom_path = os.path.join(INPUT_DIR, f"{output_name}_bottom.png")

            front_url = (row.get("front_url") or "").strip()
            top_url = (row.get("inside_top_url") or "").strip()
            bottom_url = (row.get("inside_bottom_url") or "").strip()

            print(f"\n=== Processing: {output_name} ===")

            for url, path in [
                (front_url, front_path),
                (top_url, top_path),
                (bottom_url, bottom_path),
            ]:
                try:
                    result = download_image(url, path, refresh=args.refresh)

                    if result == "downloaded":
                        downloaded += 1
                    elif result == "skipped":
                        skipped += 1
                    elif result == "blank":
                        blank += 1

                except Exception as e:
                    print(f"Error downloading {url} -> {path}: {e}")
                    errors += 1

            print(f"Done downloading images for: {output_name}")

    print("\n=== DOWNLOAD SUMMARY ===")
    print(f"Rows processed: {rows_processed}")
    print(f"Downloaded: {downloaded}")
    print(f"Skipped existing: {skipped}")
    print(f"Blank URLs: {blank}")
    print(f"Errors: {errors}")


if __name__ == "__main__":
    main()