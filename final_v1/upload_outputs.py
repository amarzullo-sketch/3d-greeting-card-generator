import csv
import os
import sys
from pathlib import Path

import boto3
from dotenv import load_dotenv


load_dotenv()

AWS_REGION = os.getenv("AWS_REGION")
S3_BUCKET = os.getenv("S3_BUCKET")
S3_PREFIX = os.getenv("S3_PREFIX", "cards/").strip("/")
CDN_BASE_URL = os.getenv("CDN_BASE_URL", "").rstrip("/")

RESULTS_CSV = Path("generated_results.csv")


def content_type(path: Path) -> str:
    if path.suffix.lower() == ".webp":
        return "image/webp"
    if path.suffix.lower() == ".png":
        return "image/png"
    return "application/octet-stream"


def upload_file(s3, local_path: Path, remote_key: str) -> str:
    s3.upload_file(
        str(local_path),
        S3_BUCKET,
        remote_key,
        ExtraArgs={"ContentType": content_type(local_path)},
    )

    if CDN_BASE_URL:
        return f"{CDN_BASE_URL}/{remote_key}"

    return f"s3://{S3_BUCKET}/{remote_key}"


def main():
    dry_run = "--upload" not in sys.argv

    if not RESULTS_CSV.exists():
        raise FileNotFoundError("generated_results.csv was not found.")

    if dry_run:
        print("DRY RUN: Nothing will be uploaded.")
        print("Use: python upload_outputs.py --upload")
        print()

    if not dry_run and (not AWS_REGION or not S3_BUCKET):
        raise ValueError(
            "Missing AWS_REGION or S3_BUCKET in .env. "
            "Keep using dry-run until you receive the real company values."
        )

    s3 = None if dry_run else boto3.client("s3", region_name=AWS_REGION)

    with RESULTS_CSV.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    for row in rows:
        name = row.get("output_filename", "").strip()
        error = row.get("error", "").strip()

        if error or not name:
            print(f"SKIP: {name or 'unnamed row'} ({error or 'missing name'})")
            continue

        # The project plan calls for the two WebP banner outputs.
        for field in ("square_output", "horizontal_output"):
            value = row.get(field, "").strip()

            if not value:
                print(f"SKIP: {name} has no {field}")
                continue

            local_path = Path(value)

            if not local_path.exists():
                print(f"MISSING: {local_path}")
                continue

            remote_key = f"{S3_PREFIX}/{local_path.name}"

            if dry_run:
                bucket_label = S3_BUCKET or "<company-bucket>"
                print(f"WOULD UPLOAD: {local_path} -> s3://{bucket_label}/{remote_key}")
            else:
                url = upload_file(s3, local_path, remote_key)
                print(f"UPLOADED: {local_path.name} -> {url}")


if __name__ == "__main__":
    main()