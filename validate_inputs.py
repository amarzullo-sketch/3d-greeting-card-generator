import csv
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

CSV_FILE = Path("cards.csv")
INPUT_DIR = Path("input")
REPORT_FILE = Path("validation_report.csv")

# Required for the current build_card.py workflow.
REQUIRED_COLUMNS = [
    "product_url",
    "front_url",
    "inside_top_url",
    "output_filename",
]

REQUIRED_LOCAL_ASSETS = {
    "front": "_front.png",
    "inside_top": "_top.png",
}


def looks_like_url(value: str) -> bool:
    parsed = urlparse(value.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def safe_filename(value: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_-]+", value.strip()))


def main():
    if not CSV_FILE.exists():
        raise FileNotFoundError(f"Missing {CSV_FILE}")

    if not INPUT_DIR.exists():
        raise FileNotFoundError(f"Missing {INPUT_DIR} folder")

    with CSV_FILE.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        rows = list(reader)
        headers = reader.fieldnames or []

    missing_columns = [col for col in REQUIRED_COLUMNS if col not in headers]

    if missing_columns:
        print("ERROR: Missing required columns:")
        for col in missing_columns:
            print(f"  - {col}")
        return

    names = [
        row.get("output_filename", "").strip()
        for row in rows
        if row.get("output_filename", "").strip()
    ]
    name_counts = Counter(names)

    report_rows = []
    pass_count = 0
    warning_count = 0
    error_count = 0

    for row_number, row in enumerate(rows, start=2):
        errors = []
        warnings = []

        output_name = row.get("output_filename", "").strip()
        front_url = row.get("front_url", "").strip()
        inside_top_url = row.get("inside_top_url", "").strip()

        for column in REQUIRED_COLUMNS:
            if not row.get(column, "").strip():
                errors.append(f"Blank required field: {column}")

        for column in ("product_url", "front_url", "inside_top_url"):
            value = row.get(column, "").strip()
            if value and not looks_like_url(value):
                errors.append(f"Invalid URL: {column}")

        # Optional field: validate only when present.
        bottom_url = row.get("inside_bottom_url", "").strip()
        if bottom_url and not looks_like_url(bottom_url):
            errors.append("Invalid URL: inside_bottom_url")

        if output_name:
            if not safe_filename(output_name):
                errors.append("output_filename contains unsafe characters")

            if name_counts[output_name] > 1:
                errors.append("Duplicate output_filename")

            for asset_name, suffix in REQUIRED_LOCAL_ASSETS.items():
                expected = INPUT_DIR / f"{output_name}{suffix}"
                if not expected.exists():
                    errors.append(f"Missing local asset: {expected}")

        if front_url and inside_top_url and front_url == inside_top_url:
            warnings.append("front_url and inside_top_url are the same image")

        if output_name.startswith("products__"):
            warnings.append("Looks like old auto-generated test row")

        if errors:
            status = "ERROR"
            error_count += 1
        elif warnings:
            status = "WARNING"
            warning_count += 1
        else:
            status = "PASS"
            pass_count += 1

        report_rows.append({
            "row_number": row_number,
            "output_filename": output_name,
            "status": status,
            "errors": " | ".join(errors),
            "warnings": " | ".join(warnings),
        })

    with REPORT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "row_number",
                "output_filename",
                "status",
                "errors",
                "warnings",
            ],
        )
        writer.writeheader()
        writer.writerows(report_rows)

    print("Validation complete.")
    print(f"PASS: {pass_count}")
    print(f"WARNING: {warning_count}")
    print(f"ERROR: {error_count}")
    print(f"Created: {REPORT_FILE}")


if __name__ == "__main__":
    main()