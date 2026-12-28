"""Draw the tray icon and the README pictures from the program's own drawing code."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import pixels
from PIL import Image, ImageDraw


def icon(size):
    im = Image.new('RGBA', (16, 16))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 15, 15), 3, (24, 25, 29, 255))
    light = (240, 240, 240, 255)
    d.rectangle((3, 3, 12, 10), light)
    d.rectangle((2, 4, 13, 9), light)
    d.rectangle((4, 11, 5, 12), light)
    for x in (5, 9):
        d.rectangle((x, 5, x + 1, 7), (24, 25, 29, 255))
    return im.resize((size, size), Image.NEAREST)


def picture(screens, columns=2, scale=2, gap=14):
    w, h = 208 * scale, 64 * scale
    rows = -(-len(screens) // columns)
    sheet = Image.new('L', (columns * (w + gap) + gap, rows * (h + gap) + gap), 42)
    for i, screen in enumerate(screens):
        sheet.paste(screen.resize((w, h), Image.NEAREST), (gap + i % columns * (w + gap), gap + i // columns * (h + gap)))
    return sheet


def scene(phase):
    full = (50, True)
    return picture([pixels.screen(('work', 'work'), phase), pixels.claude_screen('work', phase, full),
                    pixels.screen(('done', 'approve'), phase), pixels.claude_screen('done', phase, None, 'CODEX')])


sizes = [16, 32, 48, 256]
icon(256).save(ROOT / 'assets/bots.ico', sizes=[(s, s) for s in sizes], append_images=[icon(s) for s in sizes[:-1]])
first, second = scene(0), scene(1)
first.save(ROOT / 'docs/preview.gif', save_all=True, append_images=[second], duration=440, loop=0)
picture([f(s) for s in pixels.SCREEN for f in (lambda s: pixels.screen((s, s), 1), lambda s: pixels.claude_screen(s, 1))]
        ).save(ROOT / 'docs/states.png', optimize=True)
