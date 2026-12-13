"""Original kitten artwork for Meow, drawn as SVG in code.

Everything here is vector shapes written from scratch for this project.
The kitten is built from separate parts (ears, head, eyes, mouth, tail, body...) so the app
can animate them. parts() gives every part as a full 600x720 transparent layer.
sprite_svg(pose) gives one finished still picture. banner_svg() gives the animated README banner.
"""

OL = "#6f4f68"          # soft plum outline
EYE_INK = "#3b2233"     # eye outline and mouth
SHADE = "#e9c9cc"       # fur shadow
PEACH = "#ffcfa6"       # the patch on her ear, forehead stripes and tail tip
W, H = 600, 720


def _ell(cx, cy, rx, ry):
    return f"M{cx - rx} {cy} a{rx} {ry} 0 1 0 {2 * rx} 0 a{rx} {ry} 0 1 0 {-2 * rx} 0Z"


HEAD = _ell(300, 335, 238, 186)
TUFT = "M106 372 Q58 378 50 404 Q68 404 80 416 Q52 426 56 450 Q82 442 98 454 Q82 474 96 484 Q124 472 136 458Z"       # cheek fluff
EAR = "M92 258 C70 180 74 104 110 56 C170 78 232 124 268 176Z"
EAR_IN = "M124 214 C116 160 120 122 130 98 C166 112 204 142 228 178Z"
BODY = "M226 498 C176 556 152 646 184 690 Q300 724 416 690 C448 646 424 556 374 498Z"
EYE_L, EYE_R, EYE_Y = 205, 395, 366


def defs():
    return (
        "<defs>"
        '<radialGradient id="fur" cx=".4" cy=".28" r=".95">'
        '<stop offset="0" stop-color="#fffefb"/><stop offset=".55" stop-color="#fcf0ea"/>'
        '<stop offset="1" stop-color="#f3dcd9"/></radialGradient>'
        '<linearGradient id="body" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#fdf1ec"/><stop offset="1" stop-color="#efd3d2"/></linearGradient>'
        '<linearGradient id="peach" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#ffdcbc"/><stop offset="1" stop-color="#ffb98c"/></linearGradient>'
        '<linearGradient id="earin" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0" stop-color="#ffcad8"/><stop offset="1" stop-color="#ff98b6"/></linearGradient>'
        '<linearGradient id="iris" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0" stop-color="#c8703c"/><stop offset=".4" stop-color="#f6a94e"/>'
        '<stop offset="1" stop-color="#ffe7a3"/></linearGradient>'
        '<radialGradient id="blush"><stop offset="0" stop-color="#ff7fa6" stop-opacity=".85"/>'
        '<stop offset="1" stop-color="#ff7fa6" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="headclip"><path d="{HEAD}"/></clipPath>'
        f'<clipPath id="bodyclip"><path d="{BODY}"/></clipPath>'
        "</defs>"
    )


def _outlined(shapes, fill, width=10):
    """Draw shapes with one smooth outline around their union: outlines first, fills on top."""
    back = "".join(f'<path d="{d}" fill="{OL}" stroke="{OL}" stroke-width="{width}" stroke-linejoin="round"/>'
                   if not d.startswith("<") else d for d in shapes)
    front = "".join(f'<path d="{d}" fill="{fill}"/>' for d in shapes)
    return back + front


MIRROR = 'transform="translate(600 0) scale(-1 1)"'


# ------------------------------------------------------------------ body parts
def tail():
    d = "M410 680 C508 700 590 630 560 546 C550 518 520 506 504 526"
    tip = "M560 546 C550 518 520 506 504 526"
    return (
        '<g class="tail">'
        f'<path d="{d}" fill="none" stroke="{OL}" stroke-width="58" stroke-linecap="round"/>'
        f'<path d="{d}" fill="none" stroke="#fdeee6" stroke-width="48" stroke-linecap="round"/>'
        f'<path d="M410 690 C508 710 590 640 566 560" fill="none" stroke="{SHADE}" stroke-width="12" '
        'stroke-linecap="round" opacity=".55"/>'
        f'<path d="{tip}" fill="none" stroke="url(#peach)" stroke-width="48" stroke-linecap="round"/>'
        "</g>"
    )


def body():
    paws = ""
    for cx in (240, 360):
        paws += (f'<ellipse cx="{cx}" cy="688" rx="46" ry="31" fill="{OL}"/>'
                 f'<ellipse cx="{cx}" cy="688" rx="41" ry="26" fill="url(#fur)"/>'
                 f'<path d="M{cx - 15} 680 L{cx - 15} 698 M{cx} 678 L{cx} 700 M{cx + 15} 680 L{cx + 15} 698" '
                 f'stroke="{SHADE}" stroke-width="4" stroke-linecap="round" fill="none"/>')
    return (
        _outlined([BODY], "url(#body)")
        + '<g clip-path="url(#bodyclip)">'
        f'<ellipse cx="300" cy="618" rx="70" ry="86" fill="#fffaf6"/>'
        f'<ellipse cx="300" cy="520" rx="170" ry="46" fill="{SHADE}" opacity=".55"/>'
        f'<path d="M190 600 Q172 650 196 690" fill="none" stroke="{SHADE}" stroke-width="10" '
        'stroke-linecap="round" opacity=".6"/>'
        "</g>" + paws
    )


def collar():
    d = "M200 498 Q300 548 400 498"
    return (
        f'<path d="{d}" fill="none" stroke="{OL}" stroke-width="28" stroke-linecap="round"/>'
        f'<path d="{d}" fill="none" stroke="#ff6f9f" stroke-width="19" stroke-linecap="round"/>'
        '<path d="M214 492 Q300 534 386 492" fill="none" stroke="#ffa4c4" stroke-width="5" '
        'stroke-linecap="round" opacity=".8"/>'
        f'<circle cx="300" cy="540" r="21" fill="{OL}"/>'
        '<circle cx="300" cy="540" r="17" fill="#ffd65a"/>'
        '<circle cx="293" cy="533" r="6" fill="#fff6c8"/>'
        '<path d="M290 546 L310 546 M300 546 L300 558" stroke="#c78b14" stroke-width="3.5" stroke-linecap="round"/>'
    )


def ear(side):
    """One ear. side='l' has the peach patch, side='r' is cream."""
    fill = "url(#peach)" if side == "l" else "url(#fur)"
    inner = (
        f'<path d="{EAR_IN}" fill="url(#earin)"/>'
        f'<path d="M140 204 L150 168 M160 208 L174 176 M182 214 L200 186" stroke="#fff4f6" '
        'stroke-width="6" stroke-linecap="round" fill="none" opacity=".85"/>'
    )
    group = _outlined([EAR], fill) + inner
    return f"<g {MIRROR}>{group}</g>" if side == "r" else f"<g>{group}</g>"


AHOGE = "M296 158 C282 112 318 92 340 106 C322 108 316 128 330 150Z"


def head_shape(with_ears=True):
    """Ears, head, cheek fluff, shading, forehead stripes, blush, nose and whiskers."""
    ears = ear("l") + ear("r") if with_ears else ""
    tuft = _outlined([AHOGE], "url(#peach)", 8)
    # outline pass for head + both cheek tufts, then the fills
    outline = (f'<path d="{HEAD}" fill="{OL}" stroke="{OL}" stroke-width="10" stroke-linejoin="round"/>'
               f'<path d="{TUFT}" fill="{OL}" stroke="{OL}" stroke-width="10" stroke-linejoin="round"/>'
               f'<g {MIRROR}><path d="{TUFT}" fill="{OL}" stroke="{OL}" stroke-width="10" stroke-linejoin="round"/></g>')
    fills = (f'<path d="{HEAD}" fill="url(#fur)"/><path d="{TUFT}" fill="url(#fur)"/>'
             f'<g {MIRROR}><path d="{TUFT}" fill="url(#fur)"/></g>')
    crescent = (_ell(300, 335, 238, 186) + _ell(300, 305, 238, 186))
    shading = (
        '<g clip-path="url(#headclip)">'
        # peach patch over the left ear and forehead corner
        '<path d="M84 262 C92 190 150 146 246 146 C258 190 226 232 170 240 C140 246 110 256 84 262Z" '
        'fill="url(#peach)" opacity=".95"/>'
        # shadow along the chin and a soft light on the brow
        f'<path d="{crescent}" fill="{SHADE}" fill-rule="evenodd" opacity=".38"/>'
        ''
        "</g>"
        f'<path d="M276 178 Q279 194 276 206 M300 172 Q303 194 300 214 M324 178 Q321 194 324 206" '
        'fill="none" stroke="#f3b48c" stroke-width="8" stroke-linecap="round"/>'
    )
    cheeks = ""
    for cx in (130, 470):
        cheeks += (f'<ellipse cx="{cx}" cy="436" rx="46" ry="26" fill="url(#blush)"/>'
                   f'<path d="M{cx - 20} 440 L{cx - 12} 424 M{cx - 4} 442 L{cx + 4} 426 M{cx + 12} 440 L{cx + 20} 424" '
                   'stroke="#ff6f95" stroke-width="4" stroke-linecap="round" opacity=".6"/>')
    nose = ('<path d="M291 413 Q300 407 309 413 Q306 422 300 425 Q294 422 291 413Z" fill="#ff8fb0" '
            'stroke="#d9617f" stroke-width="3" stroke-linejoin="round"/>'
            '<ellipse cx="297" cy="411" rx="4" ry="2" fill="#fff" opacity=".8"/>')
    whiskers = (f'<g stroke="#b9a2c8" stroke-width="4" stroke-linecap="round" fill="none">'
                '<path d="M80 408 L34 396 M80 428 L30 434"/>'
                '<path d="M520 408 L566 396 M520 428 L570 434"/></g>')
    return ears + tuft + outline + fills + shading + cheeks + nose + whiskers


# ---------------------------------------------------------------------- face
def _eye_open(cx, ry=60, pupil=(22, 27), look=(0, 0), flick=1, wide=False):
    cy = EYE_Y
    lx, ly = look
    rx = 52
    out = (
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="{EYE_INK}"/>'
        f'<ellipse cx="{cx}" cy="{cy + 1}" rx="{rx - 5}" ry="{ry - 5}" fill="url(#iris)"/>'
        f'<clipPath id="e{cx}"><ellipse cx="{cx}" cy="{cy + 1}" rx="{rx - 5}" ry="{ry - 5}"/></clipPath>'
        f'<g clip-path="url(#e{cx})">'
        # soft shade under the lid, then a warm glow at the bottom
        f'<ellipse cx="{cx}" cy="{cy - ry + 8}" rx="56" ry="20" fill="#9a4b2a" opacity=".35"/>'
        f'<ellipse cx="{cx + lx}" cy="{cy + 5 + ly}" rx="{pupil[0]}" ry="{pupil[1]}" fill="#3a1c34"/>'
        f'<ellipse cx="{cx + lx}" cy="{cy + 5 + ly}" rx="{pupil[0] - 7}" ry="{pupil[1] - 7}" fill="#5a2c4c" opacity=".7"/>'
        f'<ellipse cx="{cx + lx * .6}" cy="{cy + 30 + ly * .6}" rx="26" ry="14" fill="#fff2b8" opacity=".75"/>'
        "</g>"
        # three sparkles: big top-left, medium bottom-right, tiny star
        f'<ellipse cx="{cx - 16 + lx * .5}" cy="{cy - 22 + ly * .5}" rx="{21 if wide else 19}" ry="{22 if wide else 20}" fill="#fff"/>'
        f'<circle cx="{cx + 20 + lx * .5}" cy="{cy + 24 + ly * .5}" r="9" fill="#fff"/>'
        f'<circle cx="{cx + 25 + lx * .5}" cy="{cy - 2 + ly * .5}" r="4.5" fill="#fff" opacity=".9"/>'
        f'<circle cx="{cx - 28 + lx * .5}" cy="{cy + 18 + ly * .5}" r="3.5" fill="#fff" opacity=".8"/>'
    )
    out_x = cx - rx + 2 if cx < 300 else cx + rx - 2
    sign = -1 if cx < 300 else 1
    out += (f'<path d="M{out_x} {cy - 10} L{out_x + sign * 15} {cy - 22}" stroke="{EYE_INK}" '
            'stroke-width="7" stroke-linecap="round"/>')
    return out


def eyes_open(look=(0, 0)):
    return _eye_open(EYE_L, look=look) + _eye_open(EYE_R, look=look)


def eyes_focus(look=(0, 0)):
    return _eye_open(EYE_L, ry=52, pupil=(23, 26), look=look) + _eye_open(EYE_R, ry=52, pupil=(23, 26), look=look)


def eyes_wide(look=(0, 0)):
    return (_eye_open(EYE_L, ry=62, pupil=(33, 37), look=look, wide=True)
            + _eye_open(EYE_R, ry=62, pupil=(33, 37), look=look, wide=True))


def eyes_happy():
    out = ""
    for cx in (EYE_L, EYE_R):
        out += (f'<path d="M{cx - 40} {EYE_Y + 18} Q{cx} {EYE_Y - 40} {cx + 40} {EYE_Y + 18}" fill="none" '
                f'stroke="{EYE_INK}" stroke-width="11" stroke-linecap="round"/>')
    return out


def eyes_closed():
    out = ""
    for cx in (EYE_L, EYE_R):
        out += (f'<path d="M{cx - 42} {EYE_Y - 2} Q{cx} {EYE_Y + 32} {cx + 42} {EYE_Y - 2}" fill="none" '
                f'stroke="{EYE_INK}" stroke-width="9" stroke-linecap="round"/>'
                f'<path d="M{cx - 42} {EYE_Y - 2} l-9 -6 M{cx + 42} {EYE_Y - 2} l9 -6" stroke="{EYE_INK}" '
                'stroke-width="6" stroke-linecap="round"/>')
    return out


def mouth_w():
    return (f'<path d="M300 427 L300 437 M300 437 Q285 455 268 441 M300 437 Q315 455 332 441" fill="none" '
            'stroke="#7a4457" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')


def mouth_open():
    return (
        '<path d="M272 438 Q300 450 328 438 Q324 474 300 476 Q276 474 272 438Z" fill="#d6475f" '
        'stroke="#7a4457" stroke-width="5" stroke-linejoin="round"/>'
        '<path d="M286 465 Q300 452 314 465 Q308 475 300 475 Q292 475 286 465Z" fill="#ff9bb0"/>'
    )


def mouth_o():
    return (f'<path d="M300 427 L300 436" stroke="#7a4457" stroke-width="5" stroke-linecap="round"/>'
            '<ellipse cx="300" cy="448" rx="11" ry="13" fill="#d6475f" stroke="#7a4457" stroke-width="5"/>')


def glasses():
    r = 66
    return (
        '<g fill="#ffffff" fill-opacity=".14" stroke="#7b5ea7" stroke-width="8">'
        f'<circle cx="{EYE_L}" cy="{EYE_Y}" r="{r}"/><circle cx="{EYE_R}" cy="{EYE_Y}" r="{r}"/></g>'
        f'<path d="M{EYE_L + r - 2} {EYE_Y - 8} Q300 {EYE_Y - 24} {EYE_R - r + 2} {EYE_Y - 8}" fill="none" '
        'stroke="#7b5ea7" stroke-width="8" stroke-linecap="round"/>'
        f'<path d="M{EYE_L - r + 4} {EYE_Y - 12} L96 {EYE_Y - 28} M{EYE_R + r - 4} {EYE_Y - 12} L504 {EYE_Y - 28}" '
        'stroke="#7b5ea7" stroke-width="7" stroke-linecap="round"/>'
        f'<path d="M{EYE_L - 40} {EYE_Y - 40} Q{EYE_L - 26} {EYE_Y - 54} {EYE_L - 8} {EYE_Y - 56} '
        f'M{EYE_R - 40} {EYE_Y - 40} Q{EYE_R - 26} {EYE_Y - 54} {EYE_R - 8} {EYE_Y - 56}" stroke="#fff" '
        'stroke-width="6" stroke-linecap="round" fill="none" opacity=".8"/>'
    )


# ------------------------------------------------- hungry / sad / cross faces
def _brow(x1, y1, x2, y2, width=9):
    return (f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{EYE_INK}" stroke-width="{width}" '
            'stroke-linecap="round" fill="none"/>')


def _water(cx, big=False):
    """A shiny pool of tears along the lower lid."""
    lift = 38 if big else 30
    return (f'<path d="M{cx - 40} {EYE_Y + 22} Q{cx} {EYE_Y + 72} {cx + 40} {EYE_Y + 22} '
            f'Q{cx} {EYE_Y + lift} {cx - 40} {EYE_Y + 22}Z" fill="#cfeeff" opacity=".9"/>'
            f'<ellipse cx="{cx + 14}" cy="{EYE_Y + 42}" rx="9" ry="5" fill="#fff" opacity=".95"/>')


def eyes_sad():
    """Big wobbly eyes with worried brows (hungry or lonely)."""
    out = (_eye_open(EYE_L, ry=58, pupil=(24, 30), look=(0, 6)) + _eye_open(EYE_R, ry=58, pupil=(24, 30), look=(0, 6)))
    out += _water(EYE_L) + _water(EYE_R)
    out += _brow(EYE_L - 44, EYE_Y - 66, EYE_L + 40, EYE_Y - 90) + _brow(EYE_R - 40, EYE_Y - 90, EYE_R + 44, EYE_Y - 66)
    return out


def eyes_cry():
    """Watery, wobbling eyes: the pool is brimming over."""
    out = (_eye_open(EYE_L, ry=60, pupil=(27, 33), look=(0, 8)) + _eye_open(EYE_R, ry=60, pupil=(27, 33), look=(0, 8)))
    out += _water(EYE_L, True) + _water(EYE_R, True)
    out += _brow(EYE_L - 44, EYE_Y - 64, EYE_L + 40, EYE_Y - 96, 10) + _brow(EYE_R - 40, EYE_Y - 96, EYE_R + 44, EYE_Y - 64, 10)
    return out


def tears():
    """Two streams of tears down the cheeks (animated by the app)."""
    out = ""
    for cx, sign in ((EYE_L, -1), (EYE_R, 1)):
        x = cx + sign * 22
        out += (f'<path d="M{x} {EYE_Y + 58} Q{x + sign * 8} {EYE_Y + 118} {x + sign * 4} {EYE_Y + 150}" '
                'fill="none" stroke="#bfe6ff" stroke-width="16" stroke-linecap="round" opacity=".75"/>'
                f'<path d="M{x} {EYE_Y + 160} q-13 22 0 34 q13 -12 0 -34Z" fill="#9fd8ff" stroke="#6fb8f0" stroke-width="3"/>'
                f'<ellipse cx="{x - 3}" cy="{EYE_Y + 180}" rx="3" ry="5" fill="#fff"/>')
    return out


def eyes_angry():
    """Hangry: the lids slant down towards the nose and the brows are thick."""
    out = ""
    for cx, sign in ((EYE_L, 1), (EYE_R, -1)):
        # sign=+1: the inner corner is on the right (left eye)
        x_out, x_in = cx - sign * 62, cx + sign * 62
        clip = (f'<clipPath id="ang{cx}"><path d="M{x_out} {EYE_Y - 40} L{x_in} {EYE_Y - 4} L{x_in} {EYE_Y + 120} '
                f'L{x_out} {EYE_Y + 120}Z"/></clipPath>')
        out += clip + f'<g clip-path="url(#ang{cx})">' + _eye_open(cx, ry=56, pupil=(23, 28), look=(sign * 2, 4)) + "</g>"
        out += _brow(x_out + sign * 2, EYE_Y - 50, x_in, EYE_Y - 8, 12)
    return out


def mouth_frown():
    return ('<path d="M300 429 L300 438 M300 438 Q286 424 270 441 M300 438 Q314 424 330 441" fill="none" '
            'stroke="#7a4457" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>')


def mouth_grr():
    return ('<path d="M274 452 Q287 436 300 450 Q313 436 326 452" fill="none" stroke="#7a4457" '
            'stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>')


def vein():
    """The little anger mark on the side of the head."""
    out = '<g fill="none" stroke="#e8453c" stroke-width="9" stroke-linecap="round">'
    cx, cy = 468, 196
    for dx, dy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        out += f'<path d="M{cx + dx * 6} {cy + dy * 6} Q{cx + dx * 20} {cy + dy * 8} {cx + dx * 26} {cy + dy * 26}"/>'
    return out + "</g>"


def face(pose):
    eyes = {"idle": '<g class="eyes">' + eyes_open() + "</g>", "working": eyes_focus(), "happy": eyes_happy(),
            "sleep": eyes_closed(), "play": eyes_wide()}[pose]
    mouth = {"idle": mouth_w(), "working": mouth_w(), "happy": mouth_open(), "sleep": mouth_w(),
             "play": mouth_o()}[pose]
    return eyes + mouth + (glasses() if pose == "working" else "")


# ------------------------------------------------------------------- extras
def heart(x, y, s, color="#ff6fa5"):
    return (f'<path transform="translate({x} {y}) scale({s})" d="M0,10 C-22,-6 -12,-24 0,-12 C12,-24 22,-6 0,10 Z" '
            f'fill="{color}"/>')


def sparkle(x, y, s, color="#ffd45a"):
    return (f'<path transform="translate({x} {y}) scale({s})" '
            f'd="M0,-14 L3.5,-3.5 L14,0 L3.5,3.5 L0,14 L-3.5,3.5 L-14,0 L-3.5,-3.5 Z" fill="{color}"/>')


def zzz():
    out = ""
    for x, y, s in ((516, 196, 16), (542, 150, 22), (566, 92, 28)):
        out += (f'<path d="M{x} {y} L{x + s} {y} L{x} {y + s} L{x + s} {y + s}" fill="none" stroke="#9d8cf0" '
                'stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>')
    return out


def happy_extras():
    return (heart(62, 150, 1.3) + heart(548, 196, 1.5) + heart(566, 110, 0.9, "#ff9fbd")
            + sparkle(36, 300, 1.1) + sparkle(566, 320, 0.95) + sparkle(120, 64, 0.75, "#fff1a8"))


def extras(pose):
    return {"happy": happy_extras(), "sleep": zzz()}.get(pose, "")


# ------------------------------------------------------------------- sprites
def cat_layers(pose, with_face=True, with_extras=True):
    tilt = {"sleep": ' transform="rotate(-7 300 505)"', "play": ' transform="rotate(5 300 505)"'}.get(pose, "")
    inner = head_shape() + (face(pose) if with_face else "")
    return tail() + body() + f"<g{tilt}>{inner}</g>" + collar() + (extras(pose) if with_extras else "")


def sprite_svg(pose, background=None):
    bg = f'<rect width="{W}" height="{H}" fill="{background}"/>' if background else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
            + defs() + bg + cat_layers(pose) + "</svg>")


def icon_svg():
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="10 20 580 580" width="580" height="580">'
            + defs() + '<rect x="10" y="20" width="580" height="580" rx="110" fill="#2a1a40"/>'
            + head_shape() + face("idle") + collar() + "</svg>")



# ------------------------------------------------------------------ accessories
def acc_bow():
    loops = ["M440 176 C420 140 392 150 396 184 C400 212 424 206 440 190Z",
             "M440 190 C470 168 500 176 494 208 C488 236 458 218 440 196Z"]
    return (_outlined(loops, "#ff7fae", 9)
            + '<path d="M404 168 Q410 180 406 194 M486 186 Q480 198 484 212" stroke="#ffc2d8" stroke-width="6" '
              'stroke-linecap="round" fill="none"/>'
            + f'<circle cx="441" cy="190" r="17" fill="{OL}"/><circle cx="441" cy="190" r="12" fill="#ff5c95"/>'
            + '<circle cx="437" cy="185" r="4" fill="#ffd0e0"/>')


def acc_crown():
    d = "M236 160 L246 108 L272 138 L300 92 L328 138 L354 108 L364 160 Q300 176 236 160Z"
    return (_outlined([d], "#ffd54f", 9)
            + '<path d="M246 148 Q300 164 354 148" stroke="#f2a900" stroke-width="6" fill="none" stroke-linecap="round"/>'
            + '<circle cx="300" cy="136" r="9" fill="#ff6fa5" stroke="#d63384" stroke-width="3"/>'
            + '<circle cx="262" cy="144" r="6" fill="#7fd6ff" stroke="#3f9fd0" stroke-width="3"/>'
            + '<circle cx="338" cy="144" r="6" fill="#a6f0c6" stroke="#3fb078" stroke-width="3"/>'
            + '<path d="M254 128 L258 118" stroke="#fff6c8" stroke-width="5" stroke-linecap="round"/>')


def acc_flower():
    out = ""
    for i in range(5):
        a = i * 72 - 90
        import math as _m
        cx, cy = 158 + 24 * _m.cos(_m.radians(a)), 214 + 24 * _m.sin(_m.radians(a))
        out += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="19" fill="{OL}"/>'
    for i in range(5):
        a = i * 72 - 90
        import math as _m
        cx, cy = 158 + 24 * _m.cos(_m.radians(a)), 214 + 24 * _m.sin(_m.radians(a))
        out += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="15" fill="#ff9ec0"/>'
    return out + f'<circle cx="158" cy="214" r="15" fill="{OL}"/><circle cx="158" cy="214" r="11" fill="#ffe36a"/>'


def acc_hat():
    d = "M262 166 L322 52 L372 150 Q316 172 262 166Z"
    stripes = ('<path d="M272 148 L306 86 M298 154 L330 96 M326 156 L346 122" stroke="#fff" stroke-width="9" '
               'stroke-linecap="round" opacity=".85" clip-path="url(#hatclip)"/>')
    return (f'<clipPath id="hatclip"><path d="{d}"/></clipPath>'
            + _outlined([d], "#8fd0ff", 9) + stripes
            + f'<circle cx="322" cy="50" r="16" fill="{OL}"/><circle cx="322" cy="50" r="12" fill="#ffd54f"/>')


def acc_scarf():
    band = "M186 492 Q300 556 414 492 L424 528 Q300 600 176 528Z"
    tail_ = "M380 546 L430 556 L444 650 L396 652Z"
    return (_outlined([band, tail_], "#ff6b6b", 9)
            + '<path d="M214 520 Q300 572 388 518" stroke="#fff" stroke-width="9" fill="none" stroke-linecap="round" opacity=".8"/>'
            + '<path d="M392 580 L438 590 M394 614 L440 624" stroke="#fff" stroke-width="8" stroke-linecap="round" opacity=".8"/>')


def part_svg(inner):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
            + defs() + inner + "</svg>")


def parts():
    """Every animatable part as its own full-size transparent layer (name -> svg text)."""
    return {
        "tail": tail(),
        "body": body(),
        "collar": collar(),
        "ear_l": ear("l"),
        "ear_r": ear("r"),
        "head": head_shape(with_ears=False),
        "eyes_open": eyes_open(),
        "eyes_focus": eyes_focus(),
        "eyes_wide": eyes_wide(),
        "eyes_happy": eyes_happy(),
        "eyes_closed": eyes_closed(),
        "mouth_w": mouth_w(),
        "mouth_open": mouth_open(),
        "mouth_o": mouth_o(),
        "eyes_sad": eyes_sad(),
        "eyes_cry": eyes_cry(),
        "eyes_angry": eyes_angry(),
        "mouth_frown": mouth_frown(),
        "mouth_grr": mouth_grr(),
        "tears": tears(),
        "vein": vein(),
        "glasses": glasses(),
        "hearts": happy_extras(),
        "zzz": zzz(),
        "acc_bow": acc_bow(),
        "acc_crown": acc_crown(),
        "acc_flower": acc_flower(),
        "acc_hat": acc_hat(),
        "acc_scarf": acc_scarf(),
    }


# ------------------------------------------------------------------- banner
BANNER_W, BANNER_H = 1100, 340

ANIM_CSS = """
.bob{animation:bob 4s ease-in-out infinite}
.bob2{animation:bob 4s ease-in-out infinite;animation-delay:-2s}
@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-8px)}}
.u{animation:userin 11s infinite}
.tool{animation:toolin 11s infinite}
.p{animation:penin 11s infinite}
@keyframes userin{0%{opacity:0}5%,88%{opacity:1}96%,100%{opacity:0}}
@keyframes toolin{0%,18%{opacity:0}24%,88%{opacity:1}96%,100%{opacity:0}}
@keyframes penin{0%,40%{opacity:0}46%,88%{opacity:1}96%,100%{opacity:0}}
.fi{animation:fi 11s infinite}
.fw{animation:fw 11s infinite}
.fh{animation:fh 11s infinite}
@keyframes fi{0%,17%{opacity:1}18%,92%{opacity:0}93%,100%{opacity:1}}
@keyframes fw{0%,17%{opacity:0}18%,41%{opacity:1}42%,100%{opacity:0}}
@keyframes fh{0%,41%{opacity:0}42%,88%{opacity:1}89%,100%{opacity:0}}
.title{animation:pulse 3.5s ease-in-out infinite}
@keyframes pulse{0%,100%{opacity:.86}50%{opacity:1}}
.fall{transform-box:fill-box;transform-origin:center;animation:fall linear infinite}
@keyframes fall{0%{transform:translate(0,-40px) rotate(0deg)}100%{transform:translate(-70px,400px) rotate(320deg)}}
.rise{animation:rise 1.2s ease both}
@keyframes rise{0%{opacity:0;transform:translateY(10px)}100%{opacity:1;transform:translateY(0)}}
.tail{transform-box:fill-box;transform-origin:0% 100%;animation:sway 3.2s ease-in-out infinite}
@keyframes sway{0%,100%{transform:rotate(-3deg)}50%{transform:rotate(7deg)}}
.eyes{transform-box:fill-box;transform-origin:center;animation:blink 5s infinite}
@keyframes blink{0%,91%,100%{transform:scaleY(1)}95%{transform:scaleY(.08)}}
"""


def _pill(x, y, w, text):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="34" rx="17" fill="#3a2556" stroke="#a078e6"/>'
            f'<text x="{x + w / 2}" y="{y + 22}">{text}</text>')


def banner_svg(state=None):
    """state=None gives the animated banner. 'idle', 'work' or 'done' give still frames for checking."""
    animated = state is None

    def cls(name):
        return f' class="{name}"' if animated else ""

    def vis(show):
        return "" if animated else f' opacity="{1 if show else 0}"'

    show_user = state in ("work", "done")
    show_tool = state in ("work", "done")
    show_ans = state == "done"
    f_idle, f_work, f_happy = state == "idle", state == "work", state == "done"

    style = "text{font-family:'Segoe UI',Helvetica,Arial,sans-serif}.mono{font-family:Consolas,'Courier New',monospace}"
    if animated:
        style += ANIM_CSS

    shapes = []
    spec = [(640, 0, "h", 9, -2), (730, 0, "s", 12, -7), (820, 0, "h", 10, -4), (910, 0, "s", 9, -9),
            (990, 0, "h", 11, -1), (570, 0, "s", 8, -6), (1060, 0, "h", 8, -10), (470, 0, "s", 7, -3)]
    for x, _, kind, dur, delay in spec:
        shape = (heart(0, 0, 0.55, "#ff7eb6") if kind == "h" else sparkle(0, 0, 0.5, "#ffd9ec"))
        anim = f' style="animation-duration:{dur + 3}s;animation-delay:{delay}s"' if animated else ""
        shapes.append(f'<g transform="translate({x} 0)"><g{cls("fall")}{anim} opacity=".5">{shape}</g></g>' if animated
                      else f'<g transform="translate({x} {60 + (x % 240)})" opacity=".45">{shape}</g>')

    svg = []
    svg.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{BANNER_W}" height="{BANNER_H}" '
               f'viewBox="0 0 {BANNER_W} {BANNER_H}" role="img" aria-label="Meow: a floating desktop AI pet assistant">')
    svg.append(defs())
    svg.append('<defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1b1325"/>'
               '<stop offset="1" stop-color="#2e1a45"/></linearGradient>'
               '<linearGradient id="title" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#ff6fb1"/>'
               '<stop offset="1" stop-color="#b48cff"/></linearGradient>'
               '<filter id="glow" x="-20%" y="-30%" width="140%" height="160%"><feGaussianBlur stdDeviation="5" result="b"/>'
               '<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'
               f'<clipPath id="card"><rect x="2" y="2" width="{BANNER_W - 4}" height="{BANNER_H - 4}" rx="26"/></clipPath></defs>')
    svg.append(f"<style>{style}</style>")
    svg.append(f'<rect x="2" y="2" width="{BANNER_W - 4}" height="{BANNER_H - 4}" rx="26" fill="url(#bg)" stroke="#d63384" stroke-opacity=".55" stroke-width="2"/>')
    svg.append('<g clip-path="url(#card)">' + "".join(shapes) + "</g>")

    svg.append(f'<text{cls("title")} x="52" y="124" font-size="84" font-weight="700" fill="url(#title)" filter="url(#glow)">Meow</text>')
    svg.append(f'<text{cls("rise")} x="54" y="166" font-size="23" fill="#eadcf6">Your floating desktop AI pet assistant</text>')
    svg.append(f'<g{cls("rise")} font-size="15" text-anchor="middle" fill="#f6ecfa"{"" if animated else ""}>'
               + _pill(54, 192, 112, "Local LLM") + _pill(178, 192, 104, "PDF Q&amp;A") + _pill(294, 192, 134, "Word &amp; Excel")
               + _pill(54, 236, 176, "Spotify &amp; YouTube") + _pill(242, 236, 140, "Asks first") + "</g>")
    svg.append(f'<text{cls("rise")} x="54" y="304" font-size="16" fill="#b9a7cc">Private by design: the model runs on your own computer.</text>')

    bx, bw = 566, 270
    svg.append(f'<g{cls("bob")}><g{cls("u")}{vis(show_user)}>'
               f'<rect x="{bx}" y="44" width="{bw}" height="52" rx="20" fill="#342252" stroke="#a078e6" stroke-width="1.5"/>'
               f'<text x="{bx + 20}" y="77" font-size="16" fill="#ffffff">play Fake Love on Spotify</text></g></g>')
    svg.append(f'<g{cls("bob2")}><g{cls("tool")}{vis(show_tool)}>'
               f'<rect x="{bx}" y="112" width="{bw}" height="38" rx="14" fill="#10281c" stroke="#3fbf6f"/>'
               f'<text class="mono" x="{bx + 14}" y="136" font-size="12.5" fill="#7ee6a4">play_spotify(song="Fake Love")</text></g>'
               f'<g{cls("p")}{vis(show_ans)}>'
               f'<rect x="{bx}" y="170" width="{bw}" height="52" rx="20" fill="#1c1426" stroke="#ff4f9a" stroke-width="1.5"/>'
               f'<path d="M{bx + 32} 221 l8 14 l14 -14 z" fill="#1c1426" stroke="#ff4f9a" stroke-width="1.5"/>'
               f'<rect x="{bx + 33}" y="219" width="21" height="4" fill="#1c1426"/>'
               f'<text x="{bx + 20}" y="203" font-size="16" fill="#f6ecfa">Opening it for you. Meow!</text></g></g>')

    # the cat, with its three moods stacked on top of each other
    base = tail() + body()
    head_open = "<g>" + head_shape()
    cat = (base + head_open
           + f'<g{cls("fi")}{vis(f_idle)}>{face("idle")}</g>'
           + f'<g{cls("fw")}{vis(f_work)}>{face("working")}</g>'
           + f'<g{cls("fh")}{vis(f_happy)}>{face("happy")}{happy_extras()}</g>'
           + "</g>" + collar())
    svg.append(f'<g{cls("bob")}><g transform="translate(838 30) scale(0.4)">{cat}</g></g>')
    svg.append("</svg>")
    return "".join(svg)
