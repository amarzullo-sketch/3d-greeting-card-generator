import csv
import os
import shutil
import subprocess
import time

INPUT_DIR = "input"
OUTPUT_DIR = "output"
CSV_FILE = os.environ.get("CARDS_CSV", "cards.csv")

CANVAS_W = 1700
CANVAS_H = 1154

BG_COLOR = "#171819"
CARD_COLOR = "#fffdf8"
BORDER_COLOR = "#e8e2d8"

os.makedirs(OUTPUT_DIR, exist_ok=True)


def run_magick(args):
    subprocess.run(["magick"] + [str(arg) for arg in args], check=True)


def composite(base, overlay, geometry, output_path):
    run_magick([
        base,
        overlay,
        "-gravity", "northwest",
        "-geometry", geometry,
        "-composite",
        output_path,
    ])


def make_caption(text, width, height, pointsize, fill, output_path, gravity="northwest"):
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
    for label in labels:
        for extension in (".png", ".jpg", ".jpeg", ".webp"):
            candidate = os.path.join(INPUT_DIR, f"{output_name}_{label}{extension}")
            if os.path.exists(candidate):
                return candidate
    return fallback


def perspective(source, mapping, output_path):
    color_path = output_path + ".color.png"
    mask_path = output_path + ".mask.png"

    common = [
        "-define", f"distort:viewport={CANVAS_W}x{CANVAS_H}+0+0",
        "-distort", "Perspective",
        mapping,
        "-crop", f"{CANVAS_W}x{CANVAS_H}+0+0",
        "+repage",
    ]

    run_magick([
        source,
        "-alpha", "off",
        "-background", "#bdbdbd",
        "-virtual-pixel", "transparent",
        *common,
        color_path,
    ])

    run_magick([
        source,
        "-alpha", "extract",
        "-background", "#bdbdbd",
        "-virtual-pixel", "transparent",
        *common,
        "-threshold", "80%",
        mask_path,
    ])

    run_magick([
        color_path,
        mask_path,
        "-alpha", "off",
        "-compose", "CopyOpacity",
        "-composite",
        output_path,
    ])

    for temp_path in (color_path, mask_path):
        if os.path.exists(temp_path):
            os.remove(temp_path)


def make_shadow(points, blur, output_path, opacity="0.38"):
    run_magick([
        "-size", f"{CANVAS_W}x{CANVAS_H}",
        "xc:none",
        "-fill", f"rgba(0,0,0,{opacity})",
        "-draw", f"polygon {points}",
        "-blur", f"0x{blur}",
        output_path,
    ])


def create_front_panel(front_path, front_caption, tmp_dir):
    photo = os.path.join(tmp_dir, "front_photo.png")
    base = os.path.join(tmp_dir, "front_base.png")
    with_photo = os.path.join(tmp_dir, "front_with_photo.png")
    caption = os.path.join(tmp_dir, "front_caption.png")
    panel = os.path.join(tmp_dir, "front_panel.png")

    # Enlarge the cover photo to match the reference card more closely.
    run_magick([
        front_path,
        "-resize", "600x520^",
        "-gravity", "center",
        "-extent", "600x520",
        photo,
    ])

    # Plain card stock with no visible outline around the front panel.
    run_magick([
        "-size", "700x760",
        f"xc:{CARD_COLOR}",
        base,
    ])

    composite(base, photo, "+50+45", with_photo)
    make_caption(front_caption, 620, 70, 31, "#211f1c", caption, gravity="center")
    composite(with_photo, caption, "+40+600", panel)

    return panel


def create_info_panel(top_path, banner_text, subtitle, organization, message_text, tmp_dir):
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
        "-resize", "260x230^",
        "-gravity", "center",
        "-extent", "260x230",
        photo,
    ])

    run_magick([
        "-size", "760x540",
        f"xc:{CARD_COLOR}",
        base,
    ])

    composite(base, photo, "+52+58", step1)

    make_caption(banner_text, 370, 62, 28, "#211f1c", title)
    make_caption(subtitle, 370, 40, 18, "#69645e", subtitle_img)
    make_caption(message_text, 370, 175, 19, "#302d29", body)
    make_caption(organization, 640, 32, 13, "#77716a", footer, gravity="center")

    composite(step1, title, "+324+58", step2)
    composite(step2, subtitle_img, "+324+122", step3)
    composite(step3, body, "+324+172", step4)
    composite(step4, footer, "+60+468", panel)

    return panel


def create_note_panel(message_text, organization, tmp_dir):
    base = os.path.join(tmp_dir, "note_base.png")
    greeting = os.path.join(tmp_dir, "note_greeting.png")
    body = os.path.join(tmp_dir, "note_body.png")
    step = os.path.join(tmp_dir, "note_step.png")
    panel = os.path.join(tmp_dir, "note_panel.png")

    # Match the lower-right panel dimensions to the upright right panel.
    run_magick([
        "-size", "760x520",
        f"xc:{CARD_COLOR}",
        base,
    ])

    note_text = f"{message_text}\n\nWith appreciation,\n{organization}"

    make_caption("Dear Friend,", 600, 48, 24, "#211f1c", greeting)
    make_caption(note_text, 600, 270, 21, "#302d29", body)

    composite(base, greeting, "+80+54", step)
    composite(step, body, "+80+112", panel)

    return panel


def create_square_export(final_output, banner_text, subtitle, output_path, tmp_dir):
    bg = os.path.join(tmp_dir, "square_bg.png")
    scene = os.path.join(tmp_dir, "square_scene.png")
    step1 = os.path.join(tmp_dir, "square_step1.png")
    step2 = os.path.join(tmp_dir, "square_step2.png")
    title = os.path.join(tmp_dir, "square_title.png")
    subtitle_img = os.path.join(tmp_dir, "square_subtitle.png")
    final_png = os.path.join(tmp_dir, "square_final.png")

    run_magick(["-size", "1080x1080", f"xc:{BG_COLOR}", bg])
    run_magick([final_output, "-resize", "990x", scene])
    composite(bg, scene, "+45+25", step1)

    make_caption(banner_text, 940, 70, 38, "#fffdf8", title, gravity="center")
    make_caption(subtitle, 940, 42, 21, "#d8d2c9", subtitle_img, gravity="center")

    composite(step1, title, "+70+875", step2)
    composite(step2, subtitle_img, "+70+945", final_png)
    run_magick([final_png, "-quality", "92", output_path])


def create_horizontal_export(final_output, banner_text, subtitle, message_text, output_path, tmp_dir):
    bg = os.path.join(tmp_dir, "horizontal_bg.png")
    scene = os.path.join(tmp_dir, "horizontal_scene.png")
    step1 = os.path.join(tmp_dir, "horizontal_step1.png")
    step2 = os.path.join(tmp_dir, "horizontal_step2.png")
    step3 = os.path.join(tmp_dir, "horizontal_step3.png")
    title = os.path.join(tmp_dir, "horizontal_title.png")
    subtitle_img = os.path.join(tmp_dir, "horizontal_subtitle.png")
    body = os.path.join(tmp_dir, "horizontal_body.png")
    final_png = os.path.join(tmp_dir, "horizontal_final.png")

    run_magick(["-size", "1600x650", f"xc:{BG_COLOR}", bg])
    run_magick([final_output, "-resize", "735x", scene])
    composite(bg, scene, "+25+55", step1)

    make_caption(banner_text, 700, 112, 48, "#fffdf8", title)
    make_caption(subtitle, 650, 45, 24, "#d8d2c9", subtitle_img)
    make_caption(message_text, 650, 125, 21, "#f3f0ea", body)

    composite(step1, title, "+845+135", step2)
    composite(step2, subtitle_img, "+845+260", step3)
    composite(step3, body, "+845+330", final_png)
    run_magick([final_png, "-quality", "92", output_path])


def build_card_for_row(row):
    output_name = (row.get("output_filename") or "").strip()
    banner_text = (row.get("banner_text") or "").strip()
    front_caption = (row.get("front_caption") or "Happy Birthday!").strip()
    subtitle = (row.get("subtitle") or "Support a meaningful cause.").strip()
    organization = (row.get("organization") or "Changing The Present").strip()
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
        raise FileNotFoundError(f"Missing: {INPUT_DIR}/{output_name}_front.png")
    if not top_path:
        raise FileNotFoundError(f"Missing: {INPUT_DIR}/{output_name}_top.png")

    final_output = os.path.join(OUTPUT_DIR, f"{output_name}_card.png")
    square_output = os.path.join(OUTPUT_DIR, f"{output_name}_square.webp")
    horizontal_output = os.path.join(OUTPUT_DIR, f"{output_name}_horizontal.webp")

    tmp_dir = os.path.join(OUTPUT_DIR, f"_tmp_{output_name}_{int(time.time() * 1000)}")
    os.makedirs(tmp_dir, exist_ok=True)

    try:
        front_panel = create_front_panel(front_path, front_caption, tmp_dir)
        info_panel = create_info_panel(
            top_path, banner_text, subtitle, organization, message_text, tmp_dir
        )
        note_panel = create_note_panel(message_text, organization, tmp_dir)

        front_warped = os.path.join(tmp_dir, "front_warped.png")
        info_warped = os.path.join(tmp_dir, "info_warped.png")
        note_warped = os.path.join(tmp_dir, "note_warped.png")

        # The right-side panels share a wide common edge so the open card
        # matches the broader proportions of the reference image.
                # The right-side panels share a wide common edge so the open card
        # matches the broader proportions of the reference image.
        perspective(
            front_panel,
            "0,0 160,286 700,0 804,206 0,760 370,878 700,760 954,666",
            front_warped,
        )

        perspective(
            info_panel,
            "0,0 930,185 760,0 1640,245 0,540 890,650 760,540 1580,720",
            info_warped,
        )

        perspective(
            note_panel,
            "0,0 890,650 760,0 1580,720 0,540 650,950 760,540 1510,1060",
            note_warped,
        )

        canvas = os.path.join(tmp_dir, "canvas.png")
        run_magick(["-size", f"{CANVAS_W}x{CANVAS_H}", "xc:none", canvas])

        flap = os.path.join(tmp_dir, "front_flap.png")
        run_magick([
            "-size", f"{CANVAS_W}x{CANVAS_H}",
            "xc:none",
            "-fill", "#e9e6df",
            "-stroke", "#f5f2ec",
            "-strokewidth", "1.5",
            "-draw", "polygon 160,286 144,646 269,602 370,878",
            flap,
        ])

        front_shadow = os.path.join(tmp_dir, "front_shadow.png")
        info_shadow = os.path.join(tmp_dir, "info_shadow.png")
        note_shadow = os.path.join(tmp_dir, "note_shadow.png")

        make_shadow("344,878 969,666 1004,728 324,948", 22, front_shadow, "0.44")
        make_shadow("880,648 1590,720 1620,775 868,705", 18, info_shadow, "0.30")
        make_shadow("642,950 1520,1060 1475,1120 610,1015", 20, note_shadow, "0.34")

        scene1 = os.path.join(tmp_dir, "scene1.png")
        scene2 = os.path.join(tmp_dir, "scene2.png")
        scene3 = os.path.join(tmp_dir, "scene3.png")
        scene4 = os.path.join(tmp_dir, "scene4.png")
        scene5 = os.path.join(tmp_dir, "scene5.png")
        scene6 = os.path.join(tmp_dir, "scene6.png")
        inside_crease = os.path.join(tmp_dir, "inside_crease.png")

        run_magick([
            "-size", f"{CANVAS_W}x{CANVAS_H}",
            "xc:none",
            "-stroke", "rgba(154,148,138,0.80)",
            "-strokewidth", "2",
            "-fill", "none",
            "-draw", "line 890,650 1580,720",
            inside_crease,
        ])

        run_magick([canvas, note_shadow, "-composite", scene1])
        run_magick([scene1, info_shadow, "-composite", scene2])
        run_magick([scene2, front_shadow, "-composite", scene3])
        run_magick([scene3, flap, "-composite", scene4])
        run_magick([scene4, note_warped, "-composite", scene5])
        run_magick([scene5, inside_crease, "-composite", scene6])

        scene7 = os.path.join(tmp_dir, "scene7.png")
        run_magick([scene6, info_warped, "-composite", scene7])
        run_magick([scene7, front_warped, "-composite", final_output])

        front_shadow = os.path.join(tmp_dir, "front_shadow.png")
        info_shadow = os.path.join(tmp_dir, "info_shadow.png")
        note_shadow = os.path.join(tmp_dir, "note_shadow.png")

        make_shadow("344,878 969,666 1004,728 324,948", 22, front_shadow, "0.44")
        make_shadow("880,648 1590,720 1620,775 868,705", 18, info_shadow, "0.30")
        make_shadow("642,950 1520,1060 1475,1120 610,1015", 20, note_shadow, "0.34")
        scene1 = os.path.join(tmp_dir, "scene1.png")
        scene2 = os.path.join(tmp_dir, "scene2.png")
        scene3 = os.path.join(tmp_dir, "scene3.png")
        scene4 = os.path.join(tmp_dir, "scene4.png")
        scene5 = os.path.join(tmp_dir, "scene5.png")
        scene6 = os.path.join(tmp_dir, "scene6.png")
        scene7 = os.path.join(tmp_dir, "scene7.png")
        inside_crease = os.path.join(tmp_dir, "inside_crease.png")

        run_magick([
            "-size", f"{CANVAS_W}x{CANVAS_H}",
            "xc:none",
            "-stroke", "rgba(154,148,138,0.80)",
            "-strokewidth", "2",
            "-fill", "none",
            "-draw", "line 890,650 1580,720",
            inside_crease,
        ])

        run_magick([canvas, note_shadow, "-composite", scene1])
        run_magick([scene1, info_shadow, "-composite", scene2])
        run_magick([scene2, front_shadow, "-composite", scene3])
        run_magick([scene3, flap, "-composite", scene4])
        run_magick([scene4, note_warped, "-composite", scene5])
        run_magick([scene5, inside_crease, "-composite", scene6])
        scene7 = os.path.join(tmp_dir, "scene7.png")
        run_magick([scene6, info_warped, "-composite", scene7])
        run_magick([scene7, front_warped, "-composite", final_output])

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
    for name in os.listdir(OUTPUT_DIR):
        path = os.path.join(OUTPUT_DIR, name)
        if name.startswith("_tmp_") and os.path.isdir(path):
            shutil.rmtree(path, ignore_errors=True)


def main():
    cleanup_old_temp_folders()
    results = []

    with open(CSV_FILE, newline="", encoding="utf-8-sig") as csv_file:
        for row in csv.DictReader(csv_file):
            output_name = (row.get("output_filename") or "").strip()
            if not output_name:
                continue

            print(f"Processing: {output_name}")

            try:
                outputs = build_card_for_row(row)
                results.append({
                    "product_url": row.get("product_url", ""),
                    "output_filename": output_name,
                    "card_output": outputs["card_output"],
                    "square_output": outputs["square_output"],
                    "horizontal_output": outputs["horizontal_output"],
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
        writer = csv.DictWriter(
            csv_file,
            fieldnames=[
                "product_url",
                "output_filename",
                "card_output",
                "square_output",
                "horizontal_output",
                "error",
            ],
        )
        writer.writeheader()
        writer.writerows(results)

    print("Done with all rows.")
    print("Wrote generated_results.csv")


if __name__ == "__main__":
    main()