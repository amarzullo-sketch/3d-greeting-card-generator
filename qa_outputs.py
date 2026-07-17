import csv
import subprocess
from pathlib import Path

RESULTS_FILE = Path("generated_results.csv")
REPORT_FILE = Path("qa_report.csv")

EXPECTED_DIMENSIONS = {
    "card_output": (1700, 1154),
    "square_output": (1080, 1080),
    "horizontal_output": (1600, 650),
}


def image_dimensions(path: Path) -> tuple[int, int]:
    result = subprocess.run(
        ["magick", "identify", "-format", "%w,%h", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    width, height = result.stdout.strip().split(",")
    return int(width), int(height)


def main():
    if not RESULTS_FILE.exists():
        raise FileNotFoundError(f"Missing {RESULTS_FILE}")

    with RESULTS_FILE.open(newline="", encoding="utf-8-sig") as file:
        rows = list(csv.DictReader(file))

    report_rows = []
    passed = 0
    failed = 0
    skipped = 0

    for row in rows:
        output_name = (row.get("output_filename") or "").strip()
        source_error = (row.get("error") or "").strip()

        if source_error:
            report_rows.append({
                "output_filename": output_name,
                "output_type": "all",
                "path": "",
                "status": "SKIP",
                "dimensions": "",
                "expected_dimensions": "",
                "file_size_bytes": "",
                "notes": f"Build error: {source_error}",
            })
            skipped += 1
            continue

        for field, expected in EXPECTED_DIMENSIONS.items():
            path_text = (row.get(field) or "").strip()
            path = Path(path_text)

            status = "PASS"
            notes = ""
            dimensions_text = ""
            size_text = ""

            if not path_text or not path.exists():
                status = "ERROR"
                notes = "Output file is missing"
            elif path.stat().st_size == 0:
                status = "ERROR"
                notes = "Output file is empty"
            else:
                try:
                    width, height = image_dimensions(path)
                    dimensions_text = f"{width}x{height}"
                    size_text = str(path.stat().st_size)

                    if (width, height) != expected:
                        status = "ERROR"
                        notes = f"Expected {expected[0]}x{expected[1]}"
                except subprocess.CalledProcessError:
                    status = "ERROR"
                    notes = "ImageMagick could not inspect file"
                except ValueError:
                    status = "ERROR"
                    notes = "Could not read image dimensions"

            if status == "PASS":
                passed += 1
            else:
                failed += 1

            report_rows.append({
                "output_filename": output_name,
                "output_type": field,
                "path": path_text,
                "status": status,
                "dimensions": dimensions_text,
                "expected_dimensions": f"{expected[0]}x{expected[1]}",
                "file_size_bytes": size_text,
                "notes": notes,
            })

    with REPORT_FILE.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "output_filename",
                "output_type",
                "path",
                "status",
                "dimensions",
                "expected_dimensions",
                "file_size_bytes",
                "notes",
            ],
        )
        writer.writeheader()
        writer.writerows(report_rows)

    print("QA complete.")
    print(f"PASS: {passed}")
    print(f"ERROR: {failed}")
    print(f"SKIP: {skipped}")
    print(f"Created: {REPORT_FILE}")


if __name__ == "__main__":
    main()