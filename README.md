# 3D Greeting Card Image Generator

This project uses Python and ImageMagick to generate 3D greeting-card mockups from data in `cards.csv`.

For each card row, the workflow creates:

* A 3D card PNG
* A square WebP banner
* A horizontal WebP banner
* A results record in `generated_results.csv`
## Run the full pipeline

Run the complete workflow with one command:

```powershell
python run_pipeline.py

## Project workflow

```text
cards.csv
   ↓
generate_cards.py
   ↓
input/ image assets
   ↓
validate_inputs.py
   ↓
build_card.py
   ↓
output/ PNG + WebP files
   ↓
upload_outputs.py (dry run or future S3 upload)
```

## Main files

```text
cards.csv                 Source data for each card
generate_cards.py         Downloads front and inside image assets
build_card.py             Creates the 3D card PNG and WebP exports
validate_inputs.py        Checks CSV rows and required local assets
upload_outputs.py         Previews or uploads WebP files to S3
generated_results.csv     Build output log
validation_report.csv     Input validation report
PROJECT_HANDOFF.md        Current project status and review checklist
input/                    Downloaded source images
output/                   Generated card and banner files
```

## CSV columns

The active workflow uses these columns:

```text
product_url
front_url
inside_top_url
inside_bottom_url
banner_text
output_filename
subtitle
organization
message
front_caption
```

### Required fields

```text
product_url
front_url
inside_top_url
banner_text
output_filename
```

### Important field behavior

* `front_url` supplies the image on the outside/front of the card.
* `inside_top_url` supplies the charity or product image on the upright inside panel.
* `inside_bottom_url` is optional in the current version.
* `message` supplies the text on the lower inside panel.
* `front_caption` defaults to `Happy Birthday!` if blank.
* `output_filename` must be unique and use only letters, numbers, underscores, and hyphens.

The front cover image and inside charity image should normally be different.

## Example row

```csv
product_url,front_url,inside_top_url,inside_bottom_url,banner_text,output_filename,subtitle,organization,message,front_caption
https://example.org/product,https://example.org/cover.jpg,https://example.org/cause.jpg,,Support Cancer Research,cancer_card_2,Lung cancer research,Memorial Sloan Kettering Cancer Center,A gift has been made in your honor to support cancer research.,Happy Birthday!
```

## Filename rule

Do not use `/`, spaces, or `.png` in `output_filename`.

Use:

```text
cancer_card_2
```

Not:

```text
products/memorial-sloan-kettering-cancer-center-treat-and-prevent.png
```

## Setup

Install Python dependencies:

```powershell
pip install -r requirements.txt
```

ImageMagick must also be installed and available through the `magick` command.

## How to run

### 1. Validate the CSV and local image assets

```powershell
python validate_inputs.py
```

This creates:

```text
validation_report.csv
```

Fix any `ERROR` rows before generating final outputs.

### 2. Download or refresh input assets

```powershell
python generate_cards.py
```

This creates files such as:

```text
input/cancer_card_2_front.png
input/cancer_card_2_top.png
```

### 3. Build card and banner outputs

```powershell
python build_card.py
```

This creates files such as:

```text
output/cancer_card_2_card.png
output/cancer_card_2_square.webp
output/cancer_card_2_horizontal.webp
```

It also creates:

```text
generated_results.csv
```

### 4. Create a review contact sheet

```powershell
magick montage .\output\cancer_card_2_card.png .\output\cancer_card_3_card.png .\output\cancer_card_4_card.png .\output\cancer_card_5_card.png -thumbnail 600x600 -tile 2x2 -geometry +25+25 -background white .\output\review_contact_sheet.png
```

Open:

```text
output/review_contact_sheet.png
```

## S3 upload preparation

The project includes `upload_outputs.py`, which is currently safe to run in dry-run mode:

```powershell
python upload_outputs.py
```

Dry-run mode lists the files that would upload but does not upload anything.

A real upload requires company-provided values in a local `.env` file:

```text
AWS_REGION=
S3_BUCKET=
S3_PREFIX=
CDN_BASE_URL=
```

Do not commit `.env` or real AWS credentials. `.env` is protected by `.gitignore`.

When company S3 details and upload access are available:

```powershell
python upload_outputs.py --upload
```

## Current status

* CSV-driven card generation works locally
* Four active card variations generate successfully
* Cover and inside images are handled separately
* PNG, square WebP, and horizontal WebP outputs are generated
* Validation report and results CSV are created
* Review contact sheet is available
* S3 upload flow has been tested in dry-run mode

## Pending review / company setup

* Confirm final card visual layout
* Confirm preferred cover image source
* Confirm S3 bucket, region, and folder/prefix
* Provide company AWS upload access method
* Confirm whether hosted files should be private, public, or served through a CDN
