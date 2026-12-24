"""Run text through the font with HarfBuzz and report which characters got tagged."""
import os
import sys

import uharfbuzz as hb
from fontTools.ttLib import TTFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import BUILD

FONT = os.path.join(BUILD, "SansTacos-Regular.ttf")


class Shaper:
    def __init__(self, path=FONT):
        self.order = TTFont(path).getGlyphOrder()
        self.hbfont = hb.Font(hb.Face(hb.Blob.from_file_path(path)))

    def glyphs(self, text, features=None):
        buf = hb.Buffer()
        buf.add_codepoints([ord(c) for c in text])
        buf.guess_segment_properties()
        hb.shape(self.hbfont, buf, features or {})
        return [(self.order[i.codepoint], i.cluster) for i in buf.glyph_infos]

    def tags(self, text, features=None):
        """One entry per character: None, 'm' (mild) or 'a' (strong)."""
        out = [None] * len(text)
        for name, cluster in self.glyphs(text, features):
            suffix = name.rsplit(".", 1)[-1] if "." in name else ""
            if suffix in ("m", "a", "hm", "ha"):
                out[cluster] = suffix[-1]
        return out

    def render(self, text, features=None):
        """Text with tagged characters replaced by a block (mild) or a full block (strong)."""
        return "".join({"m": "▒", "a": "█"}.get(t, c) for c, t in zip(text, self.tags(text, features)))

    def leftovers(self, text, features=None):
        """Helper glyphs that should never survive to the end (.dbl, .rep, .c*)."""
        bad = []
        for name, _ in self.glyphs(text, features):
            if name == ".notdef":      # a character the font does not cover (emoji and so on)
                continue
            if "." in name and name.rsplit(".", 1)[-1] not in ("m", "a", "hm", "ha"):
                bad.append(name)
        return bad


if __name__ == "__main__":
    s = Shaper()
    for line in sys.argv[1:] or sys.stdin.read().splitlines():
        print(s.render(line))
