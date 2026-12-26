"""Put openly licensed fonts into the pictures of this repository.

The pictures use DejaVu Sans and DejaVu Sans Mono (license: https://dejavu-fonts.github.io/License.html).
The font files are not downloaded and not stored here. They are read from this computer. matplotlib ships them.
To name another folder that holds them, set RAMRENT_FONT_DIR.
"""
import base64
import glob
import os
import re

from ramrent import card

SANS, MONO = "PictureSans", "PictureMono"
FILES = ((SANS, 400, "DejaVuSans.ttf"), (SANS, 700, "DejaVuSans-Bold.ttf"),
         (MONO, 400, "DejaVuSansMono.ttf"), (MONO, 700, "DejaVuSansMono-Bold.ttf"))


def folder():
    """The first folder that has all four files."""
    given = os.environ.get("RAMRENT_FONT_DIR")
    if given:
        places = [given]
    else:
        home = os.path.expanduser("~")
        places = [os.path.join(home, "Library", "Fonts"), "/Library/Fonts", "/usr/share/fonts/truetype/dejavu"]
        for top in (os.path.join(home, "Library", "Python", "*", "lib", "python", "site-packages"),
                    "/opt/homebrew/lib/python3*/site-packages", "/usr/lib/python3*/site-packages", "/usr/lib/python3/dist-packages"):
            places += sorted(glob.glob(os.path.join(top, "matplotlib", "mpl-data", "fonts", "ttf")))
    for place in places:
        if all(os.path.isfile(os.path.join(place, name)) for _, _, name in FILES):
            return place
    raise SystemExit("The DejaVu fonts are not on this computer. Set RAMRENT_FONT_DIR to the folder that has " + ", ".join(f for _, _, f in FILES))


def use(body):
    """Return the SVG body with every font swapped for an embedded DejaVu font."""
    for old, new in ((card.FONT, SANS), (card.MONO, MONO), ("Menlo, monospace", MONO)):
        body = body.replace('font-family="%s"' % old, 'font-family="%s"' % new)
    left = set(re.findall(r'font-family="([^"]*)"', body)) - {SANS, MONO}
    if left:
        raise ValueError("a font that was not swapped: %s" % ", ".join(sorted(left)))
    place, faces = folder(), []
    for family, weight, name in FILES:
        with open(os.path.join(place, name), "rb") as f:
            data = base64.b64encode(f.read()).decode("ascii")
        faces.append("@font-face{font-family:%s;font-weight:%d;src:url(data:font/ttf;base64,%s) format('truetype')}" % (family, weight, data))
    return "<style>%s</style>%s" % ("".join(faces), body)
