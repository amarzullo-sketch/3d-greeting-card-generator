import os
import subprocess
import time
import csv
import shutil

OUTPUT_DIR = "output"
os.makedirs(OUTPUT_DIR, exist_ok=True)


def run_magick(args):
    subprocess.run(["magick"] + args, check=True)


def build_card_for_row(row):
    output_name = row["output_filename"].strip()
    banner_text = row["banner_text"].strip()

    front_path = f"input/{output_name}_front.png"
    top_path = f"input/{output_name}_top.png"
    bottom_path = f"input/{output_name}_bottom.png"

    final_output = f"{OUTPUT_DIR}/{output_name}_card.png"
    square_output = f"{OUTPUT_DIR}/{output_name}_square.webp"
    horizontal_output = f"{OUTPUT_DIR}/{output_name}_horizontal.webp"

    # ----------------------------
    # Check files exist
    # ----------------------------
    if not os.path.exists(front_path):
        print(f"Missing file: {front_path}")
        return
    if not os.path.exists(top_path):
        print(f"Missing file: {top_path}")
        return
    if not os.path.exists(bottom_path):
        print(f"Missing file: {bottom_path}")
        return

    tmp_dir = f"{OUTPUT_DIR}/_tmp_{output_name}_{int(time.time() * 1000)}"
    os.makedirs(tmp_dir, exist_ok=True)

    # ----------------------------
    # 1) Build clean flat panels
    # ----------------------------

    run_magick([
        front_path,
        "-resize", "480x300^",
        "-gravity", "center",
        "-extent", "480x300",
        f"{tmp_dir}/front_image.png"
    ])

    run_magick([
        "-size", "620x430",
        "canvas:white",
        f"{tmp_dir}/front_card_base.png"
    ])

    run_magick([
        f"{tmp_dir}/front_card_base.png",
        f"{tmp_dir}/front_image.png",
        "-gravity", "north",
        "-geometry", "+0+35",
        "-composite",
        f"{tmp_dir}/front_card_with_image.png"
    ])

    run_magick([
        f"{tmp_dir}/front_card_with_image.png",
        "-gravity", "south",
        "-pointsize", "28",
        "-fill", "black",
        "-annotate", "+0+22", banner_text,
        f"{tmp_dir}/front_panel.png"
    ])

    run_magick([
        top_path,
        "-resize", "620x430",
        "-background", "white",
        "-gravity", "center",
        "-extent", "620x430",
        f"{tmp_dir}/top_panel.png"
    ])

    run_magick([
        bottom_path,
        "-resize", "700x260",
        "-background", "white",
        "-gravity", "center",
        "-extent", "700x260",
        f"{tmp_dir}/bottom_panel.png"
    ])

    # ----------------------------
    # 2) Warp panels into perspective
    # ----------------------------

    run_magick([
        f"{tmp_dir}/front_panel.png",
        "-alpha", "set",
        "-virtual-pixel", "transparent",
        "-background", "none",
        "-define", "distort:viewport=1200x900+0+0",
        "-distort", "Perspective",
        "0,0 95,135 620,0 555,95 0,430 120,640 620,430 585,680",
        f"{tmp_dir}/front_warped.png"
    ])

    run_magick([
        f"{tmp_dir}/top_panel.png",
        "-alpha", "set",
        "-virtual-pixel", "transparent",
        "-background", "none",
        "-define", "distort:viewport=1200x900+0+0",
        "-distort", "Perspective",
        "0,0 720,115 620,0 1080,165 0,430 720,470 620,430 1120,555",
        f"{tmp_dir}/top_warped.png"
    ])

    run_magick([
        f"{tmp_dir}/bottom_panel.png",
        "-alpha", "set",
        "-virtual-pixel", "transparent",
        "-background", "none",
        "-define", "distort:viewport=1200x900+0+0",
        "-distort", "Perspective",
        "0,0 500,515 700,0 920,555 0,260 455,705 700,260 965,760",
        f"{tmp_dir}/bottom_warped.png"
    ])

    # ----------------------------
    # 3) Create background
    # ----------------------------

    run_magick([
        "-size", "1200x900",
        "canvas:#d9d9d9",
        f"{tmp_dir}/canvas.png"
    ])

    # ----------------------------
    # 4) Create simple floor shadows
    # ----------------------------

    run_magick([
        "-size", "1200x900",
        "xc:none",
        "-fill", "rgba(0,0,0,0.22)",
        "-draw", "polygon 80,640 610,665 575,720 60,690",
        "-blur", "0x14",
        f"{tmp_dir}/front_shadow.png"
    ])

    run_magick([
        "-size", "1200x900",
        "xc:none",
        "-fill", "rgba(0,0,0,0.16)",
        "-draw", "polygon 700,480 1130,550 1090,610 680,540",
        "-blur", "0x12",
        f"{tmp_dir}/top_shadow.png"
    ])

    run_magick([
        "-size", "1200x900",
        "xc:none",
        "-fill", "rgba(0,0,0,0.15)",
        "-draw", "polygon 455,705 965,760 930,800 420,750",
        "-blur", "0x12",
        f"{tmp_dir}/bottom_shadow.png"
    ])

    # ----------------------------
    # 5) Composite the 3D card
    # ----------------------------

    run_magick([
        f"{tmp_dir}/canvas.png",
        f"{tmp_dir}/front_shadow.png",
        "-composite",
        f"{tmp_dir}/step1.png"
    ])

    run_magick([
        f"{tmp_dir}/step1.png",
        f"{tmp_dir}/top_shadow.png",
        "-composite",
        f"{tmp_dir}/step2.png"
    ])

    run_magick([
        f"{tmp_dir}/step2.png",
        f"{tmp_dir}/bottom_shadow.png",
        "-composite",
        f"{tmp_dir}/step3.png"
    ])

    run_magick([
        f"{tmp_dir}/step3.png",
        f"{tmp_dir}/top_warped.png",
        "-composite",
        f"{tmp_dir}/step4.png"
    ])

    run_magick([
        f"{tmp_dir}/step4.png",
        f"{tmp_dir}/bottom_warped.png",
        "-composite",
        f"{tmp_dir}/step5.png"
    ])

    run_magick([
        f"{tmp_dir}/step5.png",
        f"{tmp_dir}/front_warped.png",
        "-composite",
        final_output
    ])

        # ----------------------------
    # 6) Create square WebP banner
    # ----------------------------

    square_card = f"{tmp_dir}/square_card.png"

    run_magick([
        final_output,
        "-resize", "420x330",
        square_card
    ])

    run_magick([
        "-size", "500x500",
        "canvas:#f6f0e6",
        square_card,
        "-gravity", "center",
        "-geometry", "+0-35",
        "-composite",
        "-gravity", "south",
        "-pointsize", "28",
        "-fill", "black",
        "-annotate", "+0+35", banner_text,
        square_output
    ])

    # ----------------------------
    # 7) Create horizontal WebP banner
    # ----------------------------

    horizontal_card = f"{tmp_dir}/horizontal_card.png"

    run_magick([
        final_output,
        "-resize", "260x200",
        horizontal_card
    ])

    run_magick([
        "-size", "1200x250",
        "canvas:#f6f0e6",
        horizontal_card,
        "-gravity", "west",
        "-geometry", "+40+25",
        "-composite",
        "-gravity", "center",
        "-pointsize", "42",
        "-fill", "black",
        "-annotate", "+190+0", banner_text,
        horizontal_output
    ])

    print(f"Created {final_output}")
    print(f"Created {square_output}")
    print(f"Created {horizontal_output}")
    
    shutil.rmtree(tmp_dir, ignore_errors=True)

results = []

with open("cards.csv", newline="", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)

    for row in reader:
        print(f"Processing: {row['output_filename']}")

        try:
            build_card_for_row(row)

            output_name = row["output_filename"].strip()

            results.append({
                "product_url": row["product_url"],
                "output_filename": output_name,
                "card_output": f"output/{output_name}_card.png",
                "square_output": f"output/{output_name}_square.webp",
                "horizontal_output": f"output/{output_name}_horizontal.webp",
                "error": ""
            })

        except Exception as e:
            results.append({
                "product_url": row.get("product_url", ""),
                "output_filename": row.get("output_filename", ""),
                "card_output": "",
                "square_output": "",
                "horizontal_output": "",
                "error": str(e)
            })

with open("generated_results.csv", "w", newline="", encoding="utf-8") as f:
    fieldnames = [
        "product_url",
        "output_filename",
        "card_output",
        "square_output",
        "horizontal_output",
        "error"
    ]

    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)

print("Done with all rows.")
print("Wrote generated_results.csv")