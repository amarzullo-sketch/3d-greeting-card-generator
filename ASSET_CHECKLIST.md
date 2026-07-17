# 3D Card Generator — Asset Checklist

## Goal
Generate a reusable 3D greeting-card image from a CSV row, plus square and horizontal WebP versions.

## Current input files per card
- `output_filename_front.png` — greeting-card cover image
- `output_filename_top.png` — gift/charity image
- Message text, title, subtitle, and organization from `cards.csv`

## Current outputs per card
- `output_filename_card.png`
- `output_filename_square.webp`
- `output_filename_horizontal.webp`

## Working prototype
### cancer_card_2
- [x] Front cover image works
- [x] Charity image works
- [x] Main 3D PNG generates
- [x] Square WebP generates
- [x] Horizontal WebP generates
- [ ] Final visual layout approval
- [ ] Confirm correct source-image requirements
- [ ] Confirm whether uploads/S3 links are required

## Known issues
- Bottom note typography and layout need refinement.
- Right-panel formatting needs refinement.
- Cards 3–5 still need confirmed front-cover images.
- Need supervisor confirmation on whether the inside-bottom panel should be generated from text or supplied as an image.