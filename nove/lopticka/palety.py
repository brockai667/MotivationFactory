"""Colours. glow 0 = flat print with a soft shadow, glow > 0 = light. rings = colours from the inside out.
bg/lift = background and its lighter middle; "vert" = from top to bottom instead.
fill = colour that tints the inside of the shapes (without it every shape takes the colour of its own ring)."""


def P(bg, lift, glow, ball, rings, trail=None, vert=False, fill=None):
    return dict(bg=bg, lift=lift, glow=glow, ball=ball, rings=rings.split(), trail=trail or ball, vert=vert, fill=fill)


PALETTES = {
    # the three of the first episodes
    "night": P("#0A0C16", "#161A30", 1.0, "#FAF5F5", "#FF4D4D #FF963C #FFDC3C #78E678 #3CC8E6 #5A78FF #C85AE6"),
    "paper": P("#F1E9DC", "#F7F1E6", 0.0, "#1C1A19", "#D7263D #EE5622 #CF8A00 #2E8B57 #1B998B #2E5EAA #6A4C93"),
    "pine": P("#0E2A22", "#17402F", 0.55, "#FFFFFF", "#F7F3E3 #F2C14E #F78154 #E4576E #9BC53D #5FAD56 #4D9DE0"),
    # light on dark
    "ember": P("#120706", "#2C120B", 0.95, "#FFF7E8", "#FFF1BF #FFD75E #FFB52E #FF8C1F #FF6420 #F9402A #D92A3C"),
    "abyss": P("#02101C", "#06283A", 0.95, "#F4FFFC", "#E4FFF6 #8DF5DC #2FE0D0 #22BEEA #3D93FF #6A78FF #9A6BFF"),
    "aurora": P("#07131A", "#10303A", 0.9, "#FFFFFF", "#D8FF6E #8CF57A #3FE6A0 #24D6D0 #4AA8FF #8D7BFF #E36BF0"),
    "sunset": P("#22093C", "#8A2250", 0.7, "#FFF6E6", "#FFE08A #FFBF69 #FF9A5C #FF7468 #F9578C #D457B8 #A06BF0", vert=True),
    "ice": P("#0B1A2B", "#1D3C58", 0.7, "#FFFFFF", "#FFFFFF #DDF4FF #B0E3FF #7FCBFF #56B0FF #4593F0 #6A83F0"),
    "gold": P("#0D0A06", "#261C0E", 0.75, "#FFFDF5", "#FFF3CF #FFE29A #F9CB64 #EDB23C #D99828 #C07F22 #F2D28C"),
    "neon": P("#12062B", "#2A1160", 1.05, "#FFFFFF", "#FF2FB9 #00E5FF #FF2FB9 #00E5FF #FF2FB9 #00E5FF #FF2FB9"),
    "royal": P("#0B1C5A", "#17369A", 0.25, "#FFD23F", "#FFFFFF #FFD23F #FFFFFF #FFD23F #FFFFFF #FFD23F #FFFFFF", fill="#FFFFFF"),   # gold mixed into blue would be grey
    "cherry": P("#4E0216", "#7A0C28", 0.3, "#FFFFFF", "#FFFFFF #FFD9DF #FFB3BF #FF8DA1 #FFD9DF #FFFFFF #FFB3BF"),
    "forest": P("#10211A", "#21422F", 0.4, "#FFF8E7", "#FFE9B0 #F6C453 #E98A3A #D6533C #9CC069 #5DA271 #3F8F8A"),
    "violet": P("#170B33", "#35176B", 0.8, "#FFFFFF", "#FFE3FF #FBB1FF #E67DFF #BC68FF #8F6BFF #6B86FF #5CB6FF"),
    # flat print
    "candy": P("#FFDCE8", "#FFEFF5", 0.0, "#3A0B2E", "#FF2E7E #F05A00 #D98200 #009E97 #2F6BFF #8A3FFC #C4006A"),
    "ink": P("#F3F2EE", "#FBFAF7", 0.0, "#E4002B", "#111111 #111111 #111111 #111111 #111111 #111111 #111111"),
    "mint": P("#CDEFDF", "#E4F9F0", 0.0, "#0B3D2E", "#0B6E4F #B5179E #1F7A8C #E4572E #2455A4 #C2185B #0B3D2E"),
    "sky": P("#B9E0FF", "#E2F3FF", 0.0, "#0B2A5B", "#0B2A5B #D7263D #E06C00 #0B2A5B #1F6FD0 #7B2CBF #0B2A5B"),
    "bee": P("#FFC61A", "#FFD95A", 0.0, "#17130A", "#17130A #17130A #17130A #17130A #17130A #17130A #17130A"),
    "lavender": P("#E3DBFF", "#F3EFFF", 0.0, "#24115C", "#5B2EFF #8B2FC9 #D0279B #E63950 #D97400 #14867A #2A6FDB"),
    "bauhaus": P("#EBE3D1", "#F4EEE0", 0.0, "#1A1A1A", "#D62718 #1D3F8F #C78600 #1A1A1A #D62718 #1D3F8F #C78600"),
    "coral": P("#F0524A", "#F8736A", 0.0, "#2B061E", "#FFF4E6 #2B061E #FFF4E6 #2B061E #FFF4E6 #2B061E #FFF4E6"),
    "teal": P("#065A5F", "#0B7379", 0.0, "#FFFFFF", "#FFF6E0 #FFD166 #FFF6E0 #FFD166 #FFF6E0 #FFD166 #FFF6E0"),
    "sand": P("#EBD5B3", "#F5E6CC", 0.0, "#2F1B12", "#8C2F1B #C2561A #2F1B12 #1E6B6B #8C2F1B #C2561A #2F1B12"),
}


def lum(h):
    v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]


def contrast(a, b):
    a, b = lum(a), lum(b)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


if __name__ == "__main__":
    for k, p in PALETTES.items():
        worst = min((contrast(c, b), c) for c in p["rings"] for b in (p["bg"], p["lift"]))
        ball = min(contrast(p["ball"], b) for b in (p["bg"], p["lift"]))
        print(f"{k:10s} ball {ball:5.1f}  weakest ring {worst[0]:4.1f} {worst[1]} {'<-- weak' if worst[0] < 2.2 or ball < 4 else ''}")
