import csv
import os
import shutil
import subprocess
import time

# Reference-layout 3D card generator
INPUT_DIR = "input"
OUTPUT_DIR = "output"
CSV_FILE = os.environ.get("CARDS_CSV", "cards.csv")

# Same aspect ratio as the supplied reference image (850 x 577), doubled.
CANVAS_W = 1700
CANVAS_H = 1154

BG_COLOR = "#171819"
CARD_COLOR = "#fffdf8"
BORDER_COLOR = "#e8e2d8"

os.makedirs(OUTPUT_DIR, exist_ok=True)


def run_magick(args):
    """Run ImageMagick and stop when a command fails."""
    subprocess.run(["magick"] + [str(arg) for arg in args], check=True)


def composite(base, overlay, geometry, output_path):
    """Place overlay on base at an offset such as +40+25."""
    run_magick([
        base,
        overlay,
        "-gravity", "northwest",
        "-geometry", geometry,
        "-composite",
        output_path,
    ])


def make_caption(text, width, height, pointsize, fill, output_path, gravity="northwest"):
    """Create a transparent wrapped text image."""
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
    """Look for a local input image, trying common file extensions."""
    for label in labels:
        for extension in (".png", ".jpg", ".jpeg", ".webp"):
            candidate = os.path.join(INPUT_DIR, f"{output_name}_{label}{extension}")
            if os.path.exists(candidate):
                return candidate
    return fallback


def perspective(source, mapping, output_path):
    """
    Warp a panel onto the full canvas and preserve transparency outside it.

    ImageMagick's Perspective operation can leave a gray viewport outside a warp.
    We create and warp an opacity mask separately, then copy that mask back onto
    the color image so only the transformed card panel remains visible.
    """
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
    """Build the large greeting-card cover on the left."""
    photo = os.path.join(tmp_dir, "front_photo.png")
    base = os.path.join(tmp_dir, "front_base.png")
    with_photo = os.path.join(tmp_dir, "front_with_photo.png")
    caption = os.path.join(tmp_dir, "front_caption.png")
    panel = os.path.join(tmp_dir, "front_panel.png")

    run_magick([
        front_path,
        "-resize", "520x315^",
        "-gravity", "center",
        "-extent", "520x315",
        photo,
    ])

    run_magick([
        "-size", "700x760",
        f"xc:{CARD_COLOR}",
        "-stroke", BORDER_COLOR,
        "-strokewidth", "2",
        "-fill", "none",
        "-draw", "rectangle 16,16 684,744",
        base,
    ])

    composite(base, photo, "+90+112", with_photo)
    make_caption(front_caption, 560, 70, 27, "#211f1c", caption, gravity="center")
    composite(with_photo, caption, "+70+610", panel)
    return panel


def create_info_panel(top_path, banner_text, subtitle, organization, message_text, tmp_dir):
    """Build the charity/gift-information panel on the upper right."""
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
        "-resize", "220x175^",
        "-gravity", "center",
        "-extent", "220x175",
        photo,
    ])

    run_magick([
        "-size", "760x540",
        f"xc:{CARD_COLOR}",
        "-stroke", BORDER_COLOR,
        "-strokewidth", "2",
        "-fill", "none",
        "-draw", "rectangle 16,16 744,524",
        base,
    ])

    composite(base, photo, "+54+65", step1)
    make_caption(banner_text, 360, 58, 22, "#211f1c", title)
    make_caption(subtitle, 360, 35, 15, "#69645e", subtitle_img)
    make_caption(message_text, 360, 160, 16, "#302d29", body)
    make_caption(organization, 640, 28, 12, "#77716a", footer, gravity="center")

    composite(step1, title, "+330+64", step2)
    composite(step2, subtitle_img, "+330+122", step3)
    composite(step3, body, "+330+170", step4)
    composite(step4, footer, "+60+470", panel)
    return panel


def create_note_panel(message_text, organization, tmp_dir):
    """Build the personal note that lies flat in the foreground."""
    base = os.path.join(tmp_dir, "note_base.png")
    greeting = os.path.join(tmp_dir, "note_greeting.png")
    body = os.path.join(tmp_dir, "note_body.png")
    step = os.path.join(tmp_dir, "note_step.png")
    panel = os.path.join(tmp_dir, "note_panel.png")

    run_magick([
        "-size", "980x520",
        f"xc:{CARD_COLOR}",
        "-stroke", BORDER_COLOR,
        "-strokewidth", "2",
        "-fill", "none",
        "-draw", "rectangle 16,16 964,504",
        base,
    ])

    note_text = f"{message_text}\n\nWith appreciation,\n{organization}"

    make_caption("Dear Friend,", 720, 42, 21, "#211f1c", greeting)
    make_caption(note_text, 720, 220, 19, "#302d29", body)

    composite(base, greeting, "+126+58", step)
    composite(step, body, "+126+108", panel)
    return panel


def create_square_export(final_output, banner_text, subtitle, output_path, tmp_dir):
    """Create a square social export with its own framing."""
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
    """Create a horizontal marketing export with copy beside the scene."""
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
    front_caption = (row.get("front_caption") or banner_text).strip()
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

        # Corner coordinates come from the actual reference composition,
        # scaled from 850x577 to this 1700x1154 canvas.
        perspective(
            front_panel,
            "0,0 196,298 700,0 840,216 0,760 406,890 700,760 990,676",
            front_warped,
        )
        perspective(
            info_panel,
            "0,0 1078,198 760,0 1680,262 0,540 964,670 760,540 1536,766",
            info_warped,
        )
        perspective(
            note_panel,
            "0,0 960,700 980,0 1380,780 0,520 700,840 980,520 1430,1078",
            note_warped,
        )

        canvas = os.path.join(tmp_dir, "canvas.png")
        run_magick(["-size", f"{CANVAS_W}x{CANVAS_H}", f"xc:{BG_COLOR}", canvas])

        # Physical detail: folded back flap and a thin lower edge behind the front cover.
        flap = os.path.join(tmp_dir, "front_flap.png")
        run_magick([
            "-size", f"{CANVAS_W}x{CANVAS_H}",
            "xc:none",
            "-fill", "#e9e6df",
            "-stroke", "#f5f2ec",
            "-strokewidth", "1.5",
            "-draw", "polygon 196,298 180,658 305,614 406,890",
            flap,
        ])

        front_edge = os.path.join(tmp_dir, "front_edge.png")
        run_magick([
            "-size", f"{CANVAS_W}x{CANVAS_H}",
            "xc:none",
            "-fill", "#e4e0d8",
            "-stroke", "none",
            "-draw", "polygon 406,890 990,676 990,690 406,905",
            front_edge,
        ])

        front_shadow = os.path.join(tmp_dir, "front_shadow.png")
        info_shadow = os.path.join(tmp_dir, "info_shadow.png")
        note_shadow = os.path.join(tmp_dir, "note_shadow.png")

        make_shadow("380,890 1005,676 1040,738 360,960", 22, front_shadow, "0.44")
        make_shadow("960,670 1540,766 1570,825 940,724", 18, info_shadow, "0.34")
        make_shadow("690,840 1435,1078 1380,1135 650,910", 20, note_shadow, "0.34")

        scene1 = os.path.join(tmp_dir, "scene1.png")
        scene2 = os.path.join(tmp_dir, "scene2.png")
        scene3 = os.path.join(tmp_dir, "scene3.png")
        scene4 = os.path.join(tmp_dir, "scene4.png")
        scene5 = os.path.join(tmp_dir, "scene5.png")
        scene6 = os.path.join(tmp_dir, "scene6.png")
        scene7 = os.path.join(tmp_dir, "scene7.png")
        scene8 = os.path.join(tmp_dir, "scene8.png")

        # Layer order matters: note first, then right panel, then the front cover.
        run_magick([canvas, info_shadow, "-composite", scene1])
        run_magick([scene1, note_shadow, "-composite", scene2])
        run_magick([scene2, front_shadow, "-composite", scene3])
        run_magick([scene3, flap, "-composite", scene4])
        run_magick([scene4, front_edge, "-composite", scene5])
        run_magick([scene5, note_warped, "-composite", scene6])
        run_magick([scene6, info_warped, "-composite", scene7])
        run_magick([scene7, front_warped, "-composite", scene8])
        run_magick([scene8, final_output])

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
