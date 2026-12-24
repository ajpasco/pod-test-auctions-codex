"""Local sample pair for the photo picker, independent of public storage."""

import tempfile
from pathlib import Path

from PIL import Image, ImageDraw
from sqlalchemy.ext.asyncio import AsyncEngine

from app.settings import Settings


async def seed(settings: Settings, _database: AsyncEngine) -> None:
    settings.require_local()


def samples(settings: Settings) -> Path:
    settings.require_local()
    directory = Path(tempfile.mkdtemp(prefix="lotline-sell-"))
    for name, color in (("sunrise", "#f35b33"), ("sunset", "#c03624")):
        poster = Image.new("RGB", (960, 640), "#eee5cf")
        draw = ImageDraw.Draw(poster)
        draw.ellipse((360, 96, 600, 336), fill=color)
        for offset in range(0, 300, 24):
            draw.arc(
                (-200, 260 + offset, 1190, 960 + offset),
                190,
                350,
                fill="#184455",
                width=12,
            )
        poster.save(directory / f"{name}.png")
    return directory


if __name__ == "__main__":
    print(samples(Settings.load()))
