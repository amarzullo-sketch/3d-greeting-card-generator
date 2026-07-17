# 3D Greeting Card Generator — Project Handoff

## What the workflow does

This project generates greeting-card assets from `cards.csv`.

For each card row, it creates:

* A 3D card PNG
* A square WebP banner
* A horizontal WebP banner
* A row in `generated_results.csv` showing the generated output paths or any errors

## Current status

* Card generation workflow is working locally
* Four card variations generate successfully
* Front cover images and inside charity images are handled separately
* Input validation passes for the active card rows
* A review contact sheet is available at:

```text
output/review_contact_sheet.png
```

* S3 upload logic is prepared and tested in dry-run mode
* Real S3 upload is pending company bucket details and AWS access

## Main files

```text
cards.csv                Source card data
generate_cards.py        Downloads/creates local input assets
build_card.py            Generates card PNGs and WebP outputs
validate_inputs.py       Checks CSV rows and required local input assets
upload_outputs.py        Previews or uploads generated WebPs to S3
generated_results.csv    Output log from the most recent build
validation_report.csv    Validation results
output/                  Generated PNG and WebP files
input/                   Downloaded front and inside image assets
```

## Local workflow

### 1. Validate inputs

```powershell
python validate_inputs.py
```

### 2. Generate or refresh local image assets

```powershell
python generate_cards.py
```

### 3. Build card and banner outputs

```powershell
python build_card.py
```

### 4. Create review contact sheet

```powershell
magick montage .\output\cancer_card_2_card.png .\output\cancer_card_3_card.png .\output\cancer_card_4_card.png .\output\cancer_card_5_card.png -thumbnail 600x600 -tile 2x2 -geometry +25+25 -background white .\output\review_contact_sheet.png
```

## S3 upload status

The S3 upload script is ready for testing but remains disabled without company configuration.

Dry-run command:

```powershell
python upload_outputs.py
```

Real upload will require:

* AWS region
* S3 bucket name
* upload folder/prefix
* company AWS access method
* confirmation of whether files should be private, public, or CDN-served

## Items to review on July 8

* Approve final card visual layout
* Confirm preferred front-cover image source
* Confirm whether all card variants should use the same cover image
* Provide S3 bucket, region, and upload prefix
* Confirm upload permissions/access method
* Confirm delivery format and CDN/public URL requirements
