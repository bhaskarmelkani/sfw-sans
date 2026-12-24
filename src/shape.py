"""Run text through the font and report which characters got masked.

Two engines: HarfBuzz (Chrome, Firefox, Android) and, on macOS, CoreText (Safari, iOS).

    python3 src/shape.py "some text"            # HarfBuzz
    python3 src/shape.py --coretext "some text"
"""
import os
import sys

from fontTools.ttLib import TTFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import BUILD, FILE_STEM

FONT = os.path.join(BUILD, f"{FILE_STEM}-Regular.ttf")
FINAL = {"m": "m", "a": "a", "mw": "m", "aw": "a", "hm": "m", "ha": "a"}   # glyph suffix -> tier


def tier_of(name):
    """'m' or 'a' if the glyph is a masked or highlighted letter, else None."""
    return FINAL.get(name.rsplit(".", 1)[-1]) if "." in name else None


class Shaper:
    """HarfBuzz."""
    engine = "harfbuzz"

    def __init__(self, path=FONT):
        import uharfbuzz as hb
        self.hb = hb
        self.order = TTFont(path).getGlyphOrder()
        self.hbfont = hb.Font(hb.Face(hb.Blob.from_file_path(path)))

    def glyphs(self, text, features=None, language=None):
        """[(glyph name, index of the character it came from)]"""
        buf = self.hb.Buffer()
        buf.add_codepoints([ord(c) for c in text])
        buf.guess_segment_properties()
        if language:
            buf.language = language
        self.hb.shape(self.hbfont, buf, features or {})
        return [(self.order[i.codepoint], i.cluster) for i in buf.glyph_infos]

    def tags(self, text, features=None):
        """One entry per character: None, 'm' (mild) or 'a' (strong)."""
        out = [None] * len(text)
        for name, cluster in self.glyphs(text, features):
            t = tier_of(name)
            if t and cluster < len(out):
                out[cluster] = t
        return out

    def render(self, text, features=None):
        """Text with masked characters replaced by a light block (mild) or a full block (strong)."""
        return "".join({"m": "▒", "a": "█"}.get(t, c) for c, t in zip(text, self.tags(text, features)))

    def leftovers(self, text, features=None):
        """Helper glyphs that should never survive to the end (.dbl, .rep, .c*, .t ...)."""
        bad = []
        for name, _ in self.glyphs(text, features):
            if name == ".notdef" or name.startswith("<"):      # a character the font does not cover
                continue
            if "." in name and tier_of(name) is None:
                bad.append(name)
        return bad


class CoreTextShaper(Shaper):
    """CoreText, the engine behind Safari and every iOS and macOS app. Needs pyobjc-framework-CoreText."""
    engine = "coretext"

    def __init__(self, path=FONT):
        import CoreText as CT
        import Foundation as F
        self.CT, self.F = CT, F
        self.order = TTFont(path).getGlyphOrder()
        descs = CT.CTFontManagerCreateFontDescriptorsFromURL(F.NSURL.fileURLWithPath_(path))
        if not descs:
            raise SystemExit(f"CoreText could not open {path}")
        self.desc = descs[0]
        self.psname = CT.CTFontDescriptorCopyAttribute(self.desc, CT.kCTFontNameAttribute)
        self.fonts = {}

    def _font(self, features):
        key = tuple(sorted((features or {}).items()))
        if key not in self.fonts:
            CT = self.CT
            desc = self.desc
            if key:
                settings = [{CT.kCTFontOpenTypeFeatureTag: tag, CT.kCTFontOpenTypeFeatureValue: int(bool(on))} for tag, on in key]
                desc = CT.CTFontDescriptorCreateCopyWithAttributes(desc, {CT.kCTFontFeatureSettingsAttribute: settings})
            self.fonts[key] = CT.CTFontCreateWithFontDescriptor(desc, 24.0, None)
        return self.fonts[key]

    def glyphs(self, text, features=None, language=None):
        CT, F = self.CT, self.F
        attrs = {CT.kCTFontAttributeName: self._font(features)}
        if language:
            attrs[CT.kCTLanguageAttributeName] = language
        line = CT.CTLineCreateWithAttributedString(F.NSAttributedString.alloc().initWithString_attributes_(text, attrs))
        utf16 = []                                    # CoreText string indices are UTF-16 offsets
        for i, ch in enumerate(text):
            utf16 += [i] * (2 if ord(ch) > 0xFFFF else 1)
        out = []
        for run in CT.CTLineGetGlyphRuns(line):
            n = CT.CTRunGetGlyphCount(run)
            ids = CT.CTRunGetGlyphs(run, (0, n), None)
            idx = CT.CTRunGetStringIndices(run, (0, n), None)
            ours = CT.CTFontCopyPostScriptName(CT.CTRunGetAttributes(run)[CT.kCTFontAttributeName]) == self.psname
            for gid, i in zip(ids, idx):
                out.append((self.order[gid] if ours else "<fallback>", utf16[i] if i < len(utf16) else len(text)))
        return out


def get_shaper(engine="harfbuzz", path=FONT):
    return CoreTextShaper(path) if engine == "coretext" else Shaper(path)


if __name__ == "__main__":
    args = sys.argv[1:]
    engine = "coretext" if "--coretext" in args else "harfbuzz"
    args = [a for a in args if a != "--coretext"]
    s = get_shaper(engine)
    for line in args or sys.stdin.read().splitlines():
        print(s.render(line))
