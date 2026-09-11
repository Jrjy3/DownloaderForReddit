from PyQt6.QtGui import QColor

from DownloaderForReddit.utils.color_utils import (
    MIN_CONTRAST,
    contrast_ratio,
    readable_color,
)

# The two panel backgrounds the app actually renders against.
DARK_PANEL = QColor(45, 45, 45)
LIGHT_PANEL = QColor(255, 255, 255)

# The configured output colors that prompted this: info is black, debug is pure blue. Both were
# chosen against a white pane and disappear on a dark one.
INFO_BLACK = QColor(0, 0, 0)
DEBUG_BLUE = QColor(0, 0, 255)
QT_LINK_BLUE = QColor(0, 0, 238)


def test_configured_colors_are_unreadable_on_a_dark_panel_before_adjustment():
    assert contrast_ratio(INFO_BLACK, DARK_PANEL) < MIN_CONTRAST
    assert contrast_ratio(DEBUG_BLUE, DARK_PANEL) < MIN_CONTRAST


def test_readable_color_lifts_each_of_them_clear_of_a_dark_panel():
    for color in (INFO_BLACK, DEBUG_BLUE, QT_LINK_BLUE):
        adjusted = readable_color(color, DARK_PANEL)
        assert contrast_ratio(adjusted, DARK_PANEL) >= MIN_CONTRAST


def test_readable_color_keeps_the_hue_it_was_given():
    """Blue stays blue -- the point is legibility, not replacing the user's configured colors."""
    adjusted = readable_color(DEBUG_BLUE, DARK_PANEL)

    assert adjusted.hue() == DEBUG_BLUE.hue()
    assert adjusted.blue() > adjusted.red() and adjusted.blue() > adjusted.green()


def test_readable_color_leaves_a_color_that_already_contrasts_untouched():
    """A light theme already works, so nothing about it should change."""
    assert readable_color(INFO_BLACK, LIGHT_PANEL) == INFO_BLACK
    assert readable_color(DEBUG_BLUE, LIGHT_PANEL) == DEBUG_BLUE


def test_readable_color_darkens_against_a_light_panel():
    washed_out = QColor(255, 255, 200)

    adjusted = readable_color(washed_out, LIGHT_PANEL)

    assert contrast_ratio(adjusted, LIGHT_PANEL) >= MIN_CONTRAST
