import csv
import os
import shutil
import subprocess
import time

INPUT_DIR = "input"
OUTPUT_DIR = "output"

CANVAS_W = 1600
CANVAS_H = 1100
BG_COLOR = "#171819"
CARD_COLOR = "#fffdf8"
BORDER_COLOR = "#e7e1d7"

os.makedirs(OUTPUT_DIR, exist_ok=True)


def run_magick(args):
    """Run ImageMagick and stop immediately if a command fails."""
    subprocess.run(["magick"] + [str(arg) for arg in args], check=True)


def composite(base, overlay, geometry, output_path):
    """Place overlay on base using a northwest offset such as +50+40."""
    run_magick([
        base,
        overlay,
        "-gravity", "northwest",
        "-geometry", geometry,
        "-composite",
        output_path,
    ])


def make_caption(text, width, height, pointsize, fill, output_path, gravity="northwest"):
    """Create a transparent, wrapped text image."""
    text = (text or "").strip()
    run_magick([
        "-background", "none",
        "-fill", fill,
        "-font", "Arial",
        "-pointsize", str(pointsize),
        "-gravity", gravity,
        "-size", f"{width}x{height}",
        f"caption:{text}",
        output_path,
    ])


def find_asset(output_name, labels, fallback=None):
    """
    Find input assets saved under names such as:
      cancer_card_2_front.png
      cancer_card_2_top.png
    """
    for label in labels:
        for extension in (".png", ".jpg", ".jpeg", ".webp"):
            candidate = os.path.join(INPUT_DIR, f"{output_name}_{label}{extension}")
            if os.path.exists(candidate):
                return candidate
    return fallback


def perspective(source, mapping, output_path):
    """
    Warp a panel onto the transparent 1600x1100 stage.
    The crop/repage prevents ImageMagick from retaining any extra canvas.
    """
    run_magick([
        source,
        "-alpha", "on",
        "-background", "none",
        "-virtual-pixel", "transparent",
        "-define", f"distort:viewport={CANVAS_W}x{CANVAS_H}+0+0",
        "-distort", "Perspective",
        mapping,
        "-crop", f"{CANVAS_W}x{CANVAS_H}+0+0",
        "+repage",
        output_path,
    ])


def create_front_panel(front_path, banner_text, tmp_dir):
    """Build the large cover panel used on the left side."""
    photo = os.path.join(tmp_dir, "front_photo.png")
    base = os.path.join(tmp_dir, "front_base.png")
    step = os.path.join(tmp_dir, "front_step.png")
    title = os.path.join(tmp_dir, "front_title.png")
    panel = os.path.join(tmp_dir, "front_panel.png")

    run_magick([
        front_path,
        "-resize", "540x370^",
        "-gravity", "center",
        "-extent", "540x370",
        photo,
    ])

    run_magick([
        "-size", "700x790",
        f"xc:{CARD_COLOR}",
        "-stroke", BORDER_COLOR,
        "-strokewidth", "2",
        "-fill", "none",
        "-draw", "rectangle 18,18 682,772",
        base,
    ])

    composite(base, photo, "+80+115", step)

    make_caption(
        banner_text,
        560,
        84,
        31,
        "#201f1c",
        title,
        gravity="center",
    )
    composite(step, title, "+70+610", panel)
    return panel


def create_info_panel(top_path, banner_text, subtitle, organization, message_text, tmp_dir):
    """Build the smaller upright charity/gift-information panel on the right."""
    photo = os.path.join(tmp_dir, "info_photo.png")
    base = os.path.join(tmp_dir, "info_base.png")
    step1 = os.path.join(tmp_dir, "info_step1.png")
    step2 = os.path.join(tmp_dir, "info_step2.png")
    step3 = os.path.join(tmp_dir, "info_step3.png")
    step4 = os.path.join(tmp_dir, "info_step4.png")
    title = os.path.join(tmp_dir, "info_title.png")
    subtitle_img = os.path.join(tmp_dir, "info_subtitle.png")
    body = os.path.join(tmp_dir, "info_body.png")
    footer = os.path.join(tmp_dir, "info_footer.png")
    panel = os.path.join(tmp_dir, "info_panel.png")

    run_magick([
        top_path,
        "-resize", "245x185^",
        "-gravity", "center",
        "-extent", "245x185",
        photo,
    ])

    run_magick([
        "-size", "760x560",
        f"xc:{CARD_COLOR}",
        "-stroke", BORDER_COLOR,
        "-strokewidth", "2",
        "-fill", "none",
        "-draw", "rectangle 18,18 742,542",
        base,
    ])

    composite(base, photo, "+52+66", step1)

    make_caption(banner_text, 345, 72, 26, "#201f1c", title)
    make_caption(subtitle, 345, 45, 18, "#615d57", subtitle_img)
    make_caption(message_text, 345, 180, 17, "#302d29", body)
    make_caption(organization, 630, 36, 14, "#77716a", footer, gravity="center")

    composite(step1, title, "+350+66", step2)
    composite(step2, subtitle_img, "+350+143", step3)
    composite(step3, body, "+350+205", step4)
    composite(step4, footer, "+65+488", panel)

    return panel


def create_note_panel(message_text, organization, tmp_dir):
    """Build the flat personal-message panel shown at the bottom."""
    base = os.path.join(tmp_dir, "note_base.png")
    greeting = os.path.join(tmp_dir, "note_greeting.png")
    body = os.path.join(tmp_dir, "note_body.png")
    step = os.path.join(tmp_dir, "note_step.png")
    panel = os.path.join(tmp_dir, "note_panel.png")

    run_magick([
        "-size", "900x500",
        f"xc:{CARD_COLOR}",
        "-stroke", BORDER_COLOR,
        "-strokewidth", "2",
        "-fill", "none",
        "-draw", "rectangle 18,18 882,482",
        base,
    ])

    note_text = (
        f"{message_text}\n\n"
        f"With appreciation,\n{organization}"
    )

    # Deliberately larger than the original version so the note remains readable after warping.
    make_caption("Dear Friend,", 690, 55, 30, "#201f1c", greeting)
    make_caption(note_text, 690, 275, 27, "#302d29", body)

    composite(base, greeting, "+104+58", step)
    composite(step, body, "+104+135", panel)

    return panel


def create_shadow(points, blur, output_path):
    """Create a soft black polygon shadow on a transparent full-size canvas."""
    run_magick([
        "-size", f"{CANVAS_W}x{CANVAS_H}",
        "xc:none",
        "-fill", "rgba(0,0,0,0.42)",
        "-draw", f"polygon {points}",
        "-blur", f"0x{blur}",
        output_path,
    ])


def create_square_export(final_output, banner_text, subtitle, output_path, tmp_dir):
    """Create a true square social image, not merely a resized main PNG."""
    bg = os.path.join(tmp_dir, "square_bg.png")
    scene = os.path.join(tmp_dir, "square_scene.png")
    step = os.path.join(tmp_dir, "square_step.png")
    title = os.path.join(tmp_dir, "square_title.png")
    subtitle_img = os.path.join(tmp_dir, "square_subtitle.png")

    run_magick(["-size", "1080x1080", f"xc:{BG_COLOR}", bg])
    run_magick([final_output, "-resize", "930x", scene])
    composite(bg, scene, "+75+65", step)

    make_caption(banner_text, 900, 82, 40, "#fffdf8", title, gravity="center")
    make_caption(subtitle, 900, 48, 23, "#d8d2c8", subtitle_img, gravity="center")

    composite(step, title, "+90+860", step)
    composite(step, subtitle_img, "+90+940", output_path)

    # Save through WebP at a reasonable quality.
    run_magick([output_path, "-quality", "92", output_path])


def create_horizontal_export(final_output, banner_text, subtitle, message_text, output_path, tmp_dir):
    """Create a wide marketing banner with the card scene on the left and copy on the right."""
    bg = os.path.join(tmp_dir, "horizontal_bg.png")
    scene = os.path.join(tmp_dir, "horizontal_scene.png")
    step1 = os.path.join(tmp_dir, "horizontal_step1.png")
    step2 = os.path.join(tmp_dir, "horizontal_step2.png")
    step3 = os.path.join(tmp_dir, "horizontal_step3.png")
    title = os.path.join(tmp_dir, "horizontal_title.png")
    subtitle_img = os.path.join(tmp_dir, "horizontal_subtitle.png")
    body = os.path.join(tmp_dir, "horizontal_body.png")

    run_magick(["-size", "1600x650", f"xc:{BG_COLOR}", bg])
    run_magick([final_output, "-resize", "710x", scene])
    composite(bg, scene, "+25+78", step1)

    make_caption(banner_text, 700, 115, 48, "#fffdf8", title)
    make_caption(subtitle, 650, 52, 25, "#d8d2c8", subtitle_img)
    make_caption(message_text, 650, 150, 22, "#f1eee7", body)

    composite(step1, title, "+835+145", step2)
    composite(step2, subtitle_img, "+835+275", step3)
    composite(step3, body, "+835+345", output_path)

    run_magick([output_path, "-quality", "92", output_path])


def build_card_for_row(row):
    output_name = (row.get("output_filename") or "").strip()
    banner_text = (row.get("banner_text") or "").strip()
    subtitle = (row.get("subtitle") or "Support a meaningful cause.").strip()
    organization = (row.get("organization") or "").strip()
    message_text = (
        row.get("message")
        or "A gift has been made in your honor to support this cause."
    ).strip()

    if not output_name:
        raise ValueError("A CSV row is missing output_filename.")
    if not banner_text:
        raise ValueError(f"{output_name} is missing banner_text.")

    front_path = find_asset(output_name, ["front"])
    top_path = find_asset(output_name, ["top", "inside_top", "inside"], fallback=front_path)

    if not front_path:
        raise FileNotFoundError(
            f"Missing front image. Expected: {INPUT_DIR}/{output_name}_front.png"
        )
    if not top_path:
        raise FileNotFoundError(
            f"Missing top image. Expected: {INPUT_DIR}/{output_name}_top.png"
        )

    final_output = os.path.join(OUTPUT_DIR, f"{output_name}_card.png")
    square_output = os.path.join(OUTPUT_DIR, f"{output_name}_square.webp")
    horizontal_output = os.path.join(OUTPUT_DIR, f"{output_name}_horizontal.webp")

    tmp_dir = os.path.join(OUTPUT_DIR, f"_tmp_{output_name}_{int(time.time() * 1000)}")
    os.makedirs(tmp_dir, exist_ok=True)

    try:
        # 1) Build three clean panels.
        front_panel = create_front_panel(front_path, banner_text, tmp_dir)
        info_panel = create_info_panel(
            top_path, banner_text, subtitle, organization, message_text, tmp_dir
        )
        note_panel = create_note_panel(message_text, organization, tmp_dir)

        # 2) Place each panel into the reference-style composition.
        front_warped = os.path.join(tmp_dir, "front_warped.png")
        info_warped = os.path.join(tmp_dir, "info_warped.png")
        note_warped = os.path.join(tmp_dir, "note_warped.png")

        perspective(
            front_panel,
            "0,0 210,205 700,0 800,160 0,790 305,865 700,790 900,770",
            front_warped,
        )
        perspective(
            info_panel,
            "0,0 965,210 760,0 1395,265 0,560 890,625 760,560 1330,680",
            info_warped,
        )
        perspective(
            note_panel,
            "0,0 565,690 900,0 1175,735 0,500 620,955 900,500 1275,1025",
            note_warped,
        )

        # 3) Dark scene + soft shadows. There is intentionally no separate gray backing shape.
        canvas = os.path.join(tmp_dir, "canvas.png")
        run_magick(["-size", f"{CANVAS_W}x{CANVAS_H}", f"xc:{BG_COLOR}", canvas])

        front_shadow = os.path.join(tmp_dir, "front_shadow.png")
        info_shadow = os.path.join(tmp_dir, "info_shadow.png")
        note_shadow = os.path.join(tmp_dir, "note_shadow.png")

        create_shadow("230,855 900,765 935,820 275,940", 22, front_shadow)
        create_shadow("880,625 1335,680 1360,735 860,680", 18, info_shadow)
        create_shadow("610,955 1280,1025 1240,1080 565,1000", 20, note_shadow)

        scene1 = os.path.join(tmp_dir, "scene1.png")
        scene2 = os.path.join(tmp_dir, "scene2.png")
        scene3 = os.path.join(tmp_dir, "scene3.png")
        scene4 = os.path.join(tmp_dir, "scene4.png")
        scene5 = os.path.join(tmp_dir, "scene5.png")
        scene6 = os.path.join(tmp_dir, "scene6.png")

        run_magick([canvas, info_shadow, "-composite", scene1])
        run_magick([scene1, note_shadow, "-composite", scene2])
        run_magick([scene2, front_shadow, "-composite", scene3])
        run_magick([scene3, info_warped, "-composite", scene4])
        run_magick([scene4, note_warped, "-composite", scene5])
        run_magick([scene5, front_warped, "-composite", scene6])
        run_magick([scene6, final_output])

        # 4) Create distinct square and horizontal exports.
        create_square_export(final_output, banner_text, subtitle, square_output, tmp_dir)
        create_horizontal_export(
            final_output,
            banner_text,
            subtitle,
            message_text,
            horizontal_output,
            tmp_dir,
        )

        print(f"Created {final_output}")
        print(f"Created {square_output}")
        print(f"Created {horizontal_output}")

        return {
            "card_output": final_output,
            "square_output": square_output,
            "horizontal_output": horizontal_output,
        }

    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def cleanup_old_temp_folders():
    """Remove abandoned temp folders from earlier test runs."""
    for name in os.listdir(OUTPUT_DIR):
        path = os.path.join(OUTPUT_DIR, name)
        if name.startswith("_tmp_") and os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)


def main():
    cleanup_old_temp_folders()
    results = []

    with open("cards.csv", newline="", encoding="utf-8-sig") as csv_file:
        reader = csv.DictReader(csv_file)

        for row in reader:
            output_name = (row.get("output_filename") or "").strip()

            if not output_name:
                continue

            print(f"Processing: {output_name}")

            try:
                output_paths = build_card_for_row(row)
                results.append({
                    "product_url": row.get("product_url", ""),
                    "output_filename": output_name,
                    "card_output": output_paths["card_output"],
                    "square_output": output_paths["square_output"],
                    "horizontal_output": output_paths["horizontal_output"],
                    "error": "",
                })
            except Exception as error:
                print(f"Error for {output_name}: {error}")
                results.append({
                    "product_url": row.get("product_url", ""),
                    "output_filename": output_name,
                    "card_output": "",
                    "square_output": "",
                    "horizontal_output": "",
                    "error": str(error),
                })

    with open("generated_results.csv", "w", newline="", encoding="utf-8") as csv_file:
        fieldnames = [
            "product_url",
            "output_filename",
            "card_output",
            "square_output",
            "horizontal_output",
            "error",
        ]
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    print("Done with all rows.")
    print("Wrote generated_results.csv")


if __name__ == "__main__":
    main()
