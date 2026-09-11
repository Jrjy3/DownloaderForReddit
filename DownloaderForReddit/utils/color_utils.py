"""Keeps text legible against whatever background the current theme paints.

The output pane's per-priority colors are stored in config.toml (defaults chosen years ago against
a white background -- info is black, debug is pure blue), and Qt's default link blue is equally
dark. Under a dark theme all of them sit a few percent away from the background and are
effectively invisible, so each is nudged along its own hue until it clears a contrast threshold
rather than being replaced with a hardcoded palette.
"""

from PyQt6.QtGui import QColor

# WCAG AA for body text.
MIN_CONTRAST = 4.5

_MAX_STEPS = 32
_STEP = 8


def relative_luminance(color: QColor) -> float:
    """WCAG relative luminance. Qt's own lightness() is HSL, which treats pure blue and pure
    yellow as equally light -- the exact case this module exists to tell apart."""
    channels = []
    for raw in (color.redF(), color.greenF(), color.blueF()):
        channels.append(
            raw / 12.92 if raw <= 0.03928 else ((raw + 0.055) / 1.055) ** 2.4
        )
    red, green, blue = channels
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast_ratio(foreground: QColor, background: QColor) -> float:
    lighter, darker = sorted(
        (relative_luminance(foreground), relative_luminance(background)), reverse=True
    )
    return (lighter + 0.05) / (darker + 0.05)


def readable_color(
    color: QColor, background: QColor, minimum: float = MIN_CONTRAST
) -> QColor:
    """Returns `color` lightened or darkened (hue and saturation kept) until it contrasts with
    `background`. A color that already passes is returned untouched, so a theme whose colors
    already work keeps exactly the colors the user configured."""
    if contrast_ratio(color, background) >= minimum:
        return color
    hue, saturation, lightness, alpha = color.getHsl()
    # getHsl reports -1 for achromatic colors (black, white, grey); fromHsl wants a real hue.
    hue = max(hue, 0)
    step = _STEP if relative_luminance(background) < 0.5 else -_STEP
    adjusted = color
    for _ in range(_MAX_STEPS):
        lightness = max(0, min(255, lightness + step))
        adjusted = QColor.fromHsl(hue, saturation, lightness, alpha)
        if contrast_ratio(adjusted, background) >= minimum:
            return adjusted
        if lightness in (0, 255):
            break
    return adjusted
