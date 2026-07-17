import argparse
import csv
import subprocess
import sys
from pathlib import Path

VALIDATION_REPORT = Path("validation_report.csv")
QA_REPORT = Path("qa_report.csv")
RESULTS_FILE = Path("generated_results.csv")
OUTPUT_DIR = Path("output")

CONTACT_SHEET_OUTPUT = OUTPUT_DIR / "review_contact_sheet.png"
CONTACT_SHEET_INPUTS = [
    OUTPUT_DIR / "cancer_card_2_card.png",
    OUTPUT_DIR / "cancer_card_3_card.png",
    OUTPUT_DIR / "cancer_card_4_card.png",
    OUTPUT_DIR / "cancer_card_5_card.png",
]


def run_step(command, step_name):
    print(f"\n=== {step_name} ===")
    print("Running:", " ".join(command))
    result = subprocess.run(command)
    if result.returncode != 0:
        print(f"{step_name} failed.")
        sys.exit(result.returncode)
    print(f"{step_name} completed.")


def read_validation_report():
    if not VALIDATION_REPORT.exists():
        print(f"Missing {VALIDATION_REPORT}")
        sys.exit(1)

    with VALIDATION_REPORT.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    errors = [row for row in rows if (row.get("status") or "").strip().upper() == "ERROR"]
    warnings = [row for row in rows if (row.get("status") or "").strip().upper() == "WARNING"]

    return rows, errors, warnings


def read_qa_report():
    if not QA_REPORT.exists():
        print(f"Missing {QA_REPORT}")
        sys.exit(1)

    with QA_REPORT.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    errors = [row for row in rows if (row.get("status") or "").strip().upper() == "ERROR"]
    skips = [row for row in rows if (row.get("status") or "").strip().upper() == "SKIP"]
    passes = [row for row in rows if (row.get("status") or "").strip().upper() == "PASS"]

    return rows, passes, errors, skips


def build_contact_sheet():
    missing = [str(path) for path in CONTACT_SHEET_INPUTS if not path.exists()]

    if missing:
        print("\nSkipping contact sheet. Missing files:")
        for path in missing:
            print(" -", path)
        return

    command = [
        "magick",
        "montage",
        str(CONTACT_SHEET_INPUTS[0]),
        str(CONTACT_SHEET_INPUTS[1]),
        str(CONTACT_SHEET_INPUTS[2]),
        str(CONTACT_SHEET_INPUTS[3]),
        "-thumbnail",
        "600x600",
        "-tile",
        "2x2",
        "-geometry",
        "+25+25",
        "-background",
        "white",
        str(CONTACT_SHEET_OUTPUT),
    ]

    run_step(command, "Create review contact sheet")


def print_results_summary():
    if not RESULTS_FILE.exists():
        print(f"Missing {RESULTS_FILE}")
        return

    with RESULTS_FILE.open(newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    total_rows = len(rows)
    error_rows = [row for row in rows if (row.get("error") or "").strip()]
    success_rows = [row for row in rows if not (row.get("error") or "").strip()]

    print("\n=== GENERATED RESULTS SUMMARY ===")
    print(f"Total rows: {total_rows}")
    print(f"Successful rows: {len(success_rows)}")
    print(f"Rows with build errors: {len(error_rows)}")

    if error_rows:
        print("Build-error rows:")
        for row in error_rows:
            print(f" - {row.get('output_filename', '')}: {row.get('error', '')}")


def main():
    parser = argparse.ArgumentParser(description="Run the full 3D card generation pipeline.")
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Force re-download of image assets in generate_cards.py",
    )
    args = parser.parse_args()

    print("=== FULL PIPELINE START ===")

    # 1) Validate inputs
    run_step(["python", "validate_inputs.py"], "Validate inputs")

    validation_rows, validation_errors, validation_warnings = read_validation_report()

    print("\n=== VALIDATION SUMMARY ===")
    print(f"Rows checked: {len(validation_rows)}")
    print(f"Warnings: {len(validation_warnings)}")
    print(f"Errors: {len(validation_errors)}")

    if validation_warnings:
        print("Validation warnings:")
        for row in validation_warnings:
            print(f" - {row.get('output_filename', '')}: {row.get('warnings', '')}")

    if validation_errors:
        print("\nStopping because validation has ERROR rows.")
        for row in validation_errors:
            print(f" - {row.get('output_filename', '')}: {row.get('errors', '')}")
        sys.exit(1)

    # 2) Download / refresh assets
    generate_command = ["python", "generate_cards.py"]
    if args.refresh:
        generate_command.append("--refresh")

    run_step(generate_command, "Generate/download input assets")

    # 3) Build cards
    run_step(["python", "build_card.py"], "Build cards and banners")

    # 4) QA outputs
    run_step(["python", "qa_outputs.py"], "QA outputs")

    qa_rows, qa_passes, qa_errors, qa_skips = read_qa_report()

    print("\n=== QA SUMMARY ===")
    print(f"Rows checked: {len(qa_rows)}")
    print(f"PASS: {len(qa_passes)}")
    print(f"ERROR: {len(qa_errors)}")
    print(f"SKIP: {len(qa_skips)}")

    if qa_errors:
        print("QA error rows:")
        for row in qa_errors:
            print(
                f" - {row.get('output_filename', '')} / "
                f"{row.get('output_type', '')}: {row.get('notes', '')}"
            )
        print("\nStopping because QA has ERROR rows.")
        sys.exit(1)

    # 5) Create review contact sheet
    build_contact_sheet()

    # 6) Results summary
    print_results_summary()

    print("\n=== FULL PIPELINE COMPLETE ===")
    print("Outputs are ready.")
    print(f"Contact sheet: {CONTACT_SHEET_OUTPUT}")


if __name__ == "__main__":
    main()