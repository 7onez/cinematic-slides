"""Style presets: palettes and fonts (all fonts are OFL Google Fonts with Vietnamese
support and static weights, so PowerPoint on Windows and Mac shows them correctly)."""

GOOGLE_FONTS_RAW = "https://raw.githubusercontent.com/google/fonts/main/ofl/"

# family -> (folder in google/fonts/ofl, {style: file})
FONT_FILES = {
    "Great Vibes": ("greatvibes", {"regular": "GreatVibes-Regular.ttf"}),
    "Charmonman": ("charmonman", {"regular": "Charmonman-Regular.ttf", "bold": "Charmonman-Bold.ttf"}),
    "Taviraj": ("taviraj", {"regular": "Taviraj-Regular.ttf", "bold": "Taviraj-Bold.ttf",
                            "italic": "Taviraj-Italic.ttf", "bolditalic": "Taviraj-BoldItalic.ttf"}),
    "Chakra Petch": ("chakrapetch", {"regular": "ChakraPetch-Regular.ttf", "bold": "ChakraPetch-Bold.ttf",
                                     "italic": "ChakraPetch-Italic.ttf",
                                     "bolditalic": "ChakraPetch-BoldItalic.ttf"}),
    "Be Vietnam Pro": ("bevietnampro", {"regular": "BeVietnamPro-Regular.ttf",
                                        "bold": "BeVietnamPro-Bold.ttf",
                                        "italic": "BeVietnamPro-Italic.ttf",
                                        "bolditalic": "BeVietnamPro-BoldItalic.ttf"}),
    "Mali": ("mali", {"regular": "Mali-Regular.ttf", "bold": "Mali-Bold.ttf",
                      "italic": "Mali-Italic.ttf", "bolditalic": "Mali-BoldItalic.ttf"}),
    # more static, Vietnamese-capable families (checked: every file downloads and covers ệỗữẫằ)
    "Bai Jamjuree": ("baijamjuree", {"regular": "BaiJamjuree-Regular.ttf", "bold": "BaiJamjuree-Bold.ttf",
                                     "italic": "BaiJamjuree-Italic.ttf", "bolditalic": "BaiJamjuree-BoldItalic.ttf"}),
    "Kanit": ("kanit", {"regular": "Kanit-Regular.ttf", "bold": "Kanit-Bold.ttf",
                        "italic": "Kanit-Italic.ttf", "bolditalic": "Kanit-BoldItalic.ttf"}),
    "Prompt": ("prompt", {"regular": "Prompt-Regular.ttf", "bold": "Prompt-Bold.ttf",
                          "italic": "Prompt-Italic.ttf", "bolditalic": "Prompt-BoldItalic.ttf"}),
    "Sarabun": ("sarabun", {"regular": "Sarabun-Regular.ttf", "bold": "Sarabun-Bold.ttf",
                            "italic": "Sarabun-Italic.ttf", "bolditalic": "Sarabun-BoldItalic.ttf"}),
    "Barlow": ("barlow", {"regular": "Barlow-Regular.ttf", "bold": "Barlow-Bold.ttf",
                          "italic": "Barlow-Italic.ttf", "bolditalic": "Barlow-BoldItalic.ttf"}),
    "Barlow Condensed": ("barlowcondensed", {"regular": "BarlowCondensed-Regular.ttf",
                                             "bold": "BarlowCondensed-Bold.ttf",
                                             "italic": "BarlowCondensed-Italic.ttf",
                                             "bolditalic": "BarlowCondensed-BoldItalic.ttf"}),
    "Philosopher": ("philosopher", {"regular": "Philosopher-Regular.ttf", "bold": "Philosopher-Bold.ttf",
                                    "italic": "Philosopher-Italic.ttf",
                                    "bolditalic": "Philosopher-BoldItalic.ttf"}),
    "Mitr": ("mitr", {"regular": "Mitr-Regular.ttf", "bold": "Mitr-Bold.ttf"}),
    "Play": ("play", {"regular": "Play-Regular.ttf", "bold": "Play-Bold.ttf"}),
    "Charm": ("charm", {"regular": "Charm-Regular.ttf", "bold": "Charm-Bold.ttf"}),
    "Anton": ("anton", {"regular": "Anton-Regular.ttf"}),
    "Lobster": ("lobster", {"regular": "Lobster-Regular.ttf"}),
    "Pacifico": ("pacifico", {"regular": "Pacifico-Regular.ttf"}),
    "Patrick Hand": ("patrickhand", {"regular": "PatrickHand-Regular.ttf"}),
    "Pinyon Script": ("pinyonscript", {"regular": "PinyonScript-Regular.ttf"}),
    "Itim": ("itim", {"regular": "Itim-Regular.ttf"}),
    # retro / vintage (9Slide reels, Dec 2026): checked for ệỗữẫằĐƯơ
    "Alfa Slab One": ("alfaslabone", {"regular": "AlfaSlabOne-Regular.ttf"}),
    "Chonburi": ("chonburi", {"regular": "Chonburi-Regular.ttf"}),
    "Bungee": ("bungee", {"regular": "Bungee-Regular.ttf"}),
    "Pattaya": ("pattaya", {"regular": "Pattaya-Regular.ttf"}),
}

PRESETS = {
    # Vietnamese ink-wash painting (thuy mac / co trang)
    "ink": {
        "fonts": {"display": "Great Vibes", "heading": "Taviraj", "body": "Taviraj", "label": "Be Vietnam Pro"},
        "colors": {
            "paper": "F3EAD7", "paper_dark": "E6D6B8", "ink": "1F2A2E", "ink_soft": "4A5A60",
            "seal": "B23A2E", "gold": "B8893C", "jade": "3E7A6B", "mist": "FFFFFF",
            "text": "2A2522", "muted": "6B5F55", "accent": "B23A2E", "card": "FBF6EA", "on_accent": "FFF7EA",
        },
        "background": "paper",
    },
    # Dark cyber / threat-intel look
    "cyber": {
        "fonts": {"display": "Chakra Petch", "heading": "Chakra Petch", "body": "Be Vietnam Pro", "label": "Chakra Petch"},
        "colors": {
            "bg": "060B18", "bg2": "0B1F3A", "panel": "0D1A30", "card": "0F2140", "line": "1F3B66",
            "cyan": "27E1F5", "magenta": "FF3D8B", "lime": "9DFF5C", "amber": "FFB020",
            "text": "E8F1FF", "muted": "8BA3C7", "accent": "27E1F5", "danger": "FF4D5E", "on_accent": "04121F",
        },
        "background": "bg",
    },
    # Red-and-gold heritage look (history, literature, ceremonies, national days)
    "heritage": {
        "fonts": {"display": "Charm", "heading": "Taviraj", "body": "Be Vietnam Pro", "label": "Be Vietnam Pro"},
        "colors": {
            "cream": "F7EEDC", "paper": "EFE2C6", "red": "B71C1C", "red_dark": "6E0F14", "gold": "C8922E",
            "gold_light": "F1CF84", "ink": "2B1A14", "jade": "2F6B5A", "text": "2B1A14", "muted": "6E5A4A",
            "accent": "B71C1C", "card": "FFF8EA", "line": "E3CFA6", "on_accent": "FFF4DE",
        },
        "background": "cream",
    },
    # Clean light editorial look (business, reports, thesis defences, pitches)
    "editorial": {
        "fonts": {"display": "Kanit", "heading": "Kanit", "body": "Be Vietnam Pro", "label": "Kanit"},
        "colors": {
            "bg": "F7F8FB", "navy": "13294B", "blue": "2563EB", "teal": "14B8A6", "amber": "F59E0B",
            "rose": "E11D48", "text": "101828", "muted": "5B6475", "accent": "2563EB", "card": "FFFFFF",
            "line": "D9DEE8", "on_accent": "FFFFFF",
        },
        "background": "bg",
    },
    # Bright, friendly education look
    "edu": {
        "fonts": {"display": "Mali", "heading": "Mali", "body": "Be Vietnam Pro", "label": "Be Vietnam Pro"},
        "colors": {
            "sky": "CDEBFF", "cream": "FFF8EC", "green": "7CC47F", "green_dark": "4E9A55",
            "orange": "FF9F43", "blue": "2E86DE", "pink": "FF6B9A", "yellow": "FFD43B", "purple": "8E6CF0",
            "text": "23324A", "muted": "5B6B82", "accent": "FF9F43", "card": "FFFFFF", "on_accent": "FFFFFF",
            "good": "2FB36B", "bad": "E5484D",
        },
        "background": "cream",
    },
    # Retro / vintage poster look: cream paper, navy, brick red, mustard, olive (9Slide #69 #120 #288)
    "retro": {
        "fonts": {"display": "Alfa Slab One", "heading": "Chonburi", "body": "Taviraj", "label": "Bungee"},
        "colors": {
            "cream": "F2E6CC", "paper": "E8D7B4", "navy": "1F2F4A", "red": "C4452E", "mustard": "E3A531",
            "olive": "6B7A45", "teal": "2F7F7A", "brown": "5A3A22", "text": "2B2118", "muted": "6E5C45",
            "accent": "C4452E", "accent2": "E3A531", "card": "FBF3E2", "line": "C9B48C", "on_accent": "FFF6E5",
            "shadow": "1F2F4A",
        },
        "background": "cream",
    },
    # Keynote look: near-black stage, vivid gradients, clean sans (9Slide #278, Liquid Glass #26 #118)
    "keynote": {
        "fonts": {"display": "Be Vietnam Pro", "heading": "Be Vietnam Pro", "body": "Be Vietnam Pro",
                  "label": "Be Vietnam Pro"},
        "colors": {
            "bg": "0A0A0C", "bg2": "16161A", "card": "1C1C1E", "line": "2C2C30", "text": "F5F5F7",
            "muted": "8E8E93", "pink": "FF375F", "purple": "BF5AF2", "blue": "0A84FF", "teal": "40C8E0",
            "orange": "FF9F0A", "green": "30D158", "accent": "0A84FF", "accent2": "BF5AF2", "on_accent": "FFFFFF",
            "glass": "FFFFFF",
        },
        "background": "bg",
    },
}


def register_brand(brand):
    """Add a brand preset from a storyboard "brand" block and return its name.

    {"name": "acme", "base": "cyber", "colors": {...}, "fonts": {...}, "background": "bg"}
    Colours and fonts not given are inherited from the base preset."""
    import copy
    name = brand.get("name", "brand")
    base = brand.get("base", "cyber")
    if base not in PRESETS:
        raise KeyError("brand base preset %r unknown (have: %s)" % (base, ", ".join(PRESETS)))
    p = copy.deepcopy(PRESETS[base])
    p["colors"].update({k: str(v).lstrip("#").upper() for k, v in brand.get("colors", {}).items()})
    p["fonts"].update(brand.get("fonts", {}))
    if brand.get("background"):
        p["background"] = brand["background"]
    PRESETS[name] = p
    return name


def color(value, preset):
    """'$name' -> preset colour, '#abc123' / 'abc123' -> hex. Returns 'RRGGBB'."""
    if value is None:
        return None
    v = str(value).strip()
    if v.startswith("$"):
        key = v[1:]
        cols = PRESETS[preset]["colors"]
        if key not in cols:
            raise KeyError("colour $%s not in preset %s (have: %s)" % (key, preset, ", ".join(cols)))
        return cols[key].upper()
    v = v.lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    if len(v) != 6:
        raise ValueError("bad colour %r" % value)
    return v.upper()


def font_family(role_or_family, preset, override=None):
    fonts = dict(PRESETS[preset]["fonts"])
    if override:
        fonts.update(override)
    return fonts.get(role_or_family, role_or_family)
