# Current Projection Issues

## Goal
Rebuild the original 3D card generator because the previous source code and exact coordinates were lost.

## Current status
- Left/front card is close to the reference.
- Python and ImageMagick pipeline runs successfully.
- Main PNG, square WebP, and horizontal WebP generate.

## Remaining issues
1. Upper-right card panel needs to lean backward more.
2. Lower-right panel must remain attached to the same fold edge.
3. Perspective coordinates are currently estimated visually.
4. Transparent output sometimes appears with extra space or a gray viewer background.
5. Need a reliable way to measure and compare projected corner coordinates.

## Important files
- `build_card.py`
- `reference/original_reference.png`
- `reference/latest_output.png`
- `cards_one.csv`