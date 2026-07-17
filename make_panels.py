from PIL import Image, ImageDraw, ImageFont
import os
import textwrap

os.makedirs("input", exist_ok=True)

front_path = "input/front.webp"
top_path = "input/top.png"
bottom_path = "input/bottom.png"

def get_font(size):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except:
        return ImageFont.load_default()

title_font = get_font(42)
subtitle_font = get_font(28)
body_font = get_font(24)
small_font = get_font(20)

# ----------------------------
# Make top.png
# ----------------------------

top = Image.new("RGB", (900, 600), "white")
draw = ImageDraw.Draw(top)

# Add border
draw.rectangle((20, 20, 880, 580), outline=(210, 210, 210), width=3)

# Add product image
front = Image.open(front_path).convert("RGB")
front.thumbnail((300, 260))
top.paste(front, (60, 80))

# Text section
draw.text((400, 80), "Treat and Prevent", fill="black", font=title_font)
draw.text((400, 140), "Lung cancer research", fill=(60, 60, 60), font=subtitle_font)

body_text = (
    "A gift has been made to support cancer research through "
    "Memorial Sloan Kettering Cancer Center."
)

wrapped = textwrap.wrap(body_text, width=34)

y = 220
for line in wrapped:
    draw.text((400, y), line, fill="black", font=body_font)
    y += 36

draw.text((400, 430), "Changing The Present", fill=(80, 80, 80), font=small_font)

top.save(top_path)

# ----------------------------
# Make bottom.png
# ----------------------------

bottom = Image.new("RGB", (900, 500), "white")
draw = ImageDraw.Draw(bottom)

# Add border
draw.rectangle((20, 20, 880, 480), outline=(210, 210, 210), width=3)

message = """Dear Friend,

A gift has been made in your honor to support lung cancer research.

With appreciation,
Changing The Present
"""

y = 80
for line in message.split("\n"):
    draw.text((100, y), line, fill="black", font=body_font)
    y += 45

bottom.save(bottom_path)

print("Created input/top.png")
print("Created input/bottom.png")