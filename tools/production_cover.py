"""Render an actual cover from the model-selected editorial candidate."""
from io import BytesIO
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont

CANDIDATES={"A":3.2, "B":34.9}


def spoiler_free_decision(result):
    """Only A depicts the setup. Preserve the original decision for review."""
    if result["text"]=="A":
        return "A", result
    if result["text"]!="B":
        raise ValueError("Unexpected thumbnail choice")
    return "A", {**result, "quality":"rejected_spoiler",
                 "selected_by":"editorial_rule", "approved_choice":"A"}


def render_cover(master, destination, choice):
    timestamp=CANDIDATES[choice]
    picture=subprocess.check_output(["ffmpeg","-v","error","-ss",str(timestamp),"-i",master,
        "-frames:v","1","-vf","scale=1280:720","-c:v","png","-f","image2pipe","-"],timeout=20)
    with Image.open(BytesIO(picture)) as img:
        base=img.convert("RGBA")
    overlay=Image.new("RGBA",(1280,720))
    draw=ImageDraw.Draw(overlay)
    for y in range(487,720):
        draw.line((0,y,1280,y),fill=(13,19,23,round((y-487)*.99)))
    output=Image.alpha_composite(base,overlay)
    draw=ImageDraw.Draw(output)
    font="/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
    draw.text((51,555),"ONE DROP",font=ImageFont.truetype(font,66),fill="#fff1c5",stroke_width=2,stroke_fill="#232429")
    draw.text((57,633),"BEFORE DAWN",font=ImageFont.truetype(font,36),fill="#f6cf9e")
    temp=destination.with_suffix(".tmp.jpg")
    output.convert("RGB").save(temp,quality=94)
    temp.replace(destination)
    return timestamp
