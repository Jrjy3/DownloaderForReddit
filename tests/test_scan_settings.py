from datetime import UTC, datetime

from DownloaderForReddit.database.model_enums import PostSortMethod
from DownloaderForReddit.database.models import Subreddit, is_scan_managed

# Naive UTC, the way SQLite hands date_last_download_utc back (see to_naive_utc).
CHECKPOINT = datetime(2026, 9, 1, 12, 0, tzinfo=UTC).replace(tzinfo=None)


def make_subreddit(sort=PostSortMethod.NEW, post_limit=None, checkpoint=CHECKPOINT):
    """A detached instance: apply_scan_settings(commit=False) never touches a session, which is
    the whole reason the dialog can edit several objects and commit once at the end."""
    subreddit = Subreddit(name="example_subreddit")
    subreddit.post_sort_method = sort
    subreddit.post_limit = post_limit
    subreddit.date_last_download_utc = checkpoint
    return subreddit


def test_a_plain_new_subreddit_is_not_scan_managed():
    """Nothing changes for a subreddit left alone: ambient browsing still queues what it sees."""
    assert is_scan_managed(PostSortMethod.NEW, None) is False
    assert is_scan_managed(PostSortMethod.NEW, 0) is False
    assert is_scan_managed(None, None) is False


def test_a_limited_or_non_new_subreddit_is_scan_managed():
    """Ambient browsing has no listing or ordering of its own, so it can honor neither setting --
    it must stop queueing these, or scrolling would download past the post limit."""
    assert is_scan_managed(PostSortMethod.NEW, 25) is True
    assert is_scan_managed(PostSortMethod.TOP_MONTH, None) is True
    assert is_scan_managed(PostSortMethod.HOT, 25) is True


def test_scan_managed_property_matches_the_objects_settings():
    assert make_subreddit(sort=PostSortMethod.TOP_MONTH).scan_managed is True
    assert make_subreddit(sort=PostSortMethod.NEW, post_limit=25).scan_managed is True
    assert make_subreddit(sort=PostSortMethod.NEW).scan_managed is False


def test_apply_scan_settings_sets_sort_and_limit():
    subreddit = make_subreddit()

    subreddit.apply_scan_settings(
        sort=PostSortMethod.TOP_MONTH, post_limit=25, commit=False
    )

    assert subreddit.post_sort_method == PostSortMethod.TOP_MONTH
    assert subreddit.post_limit == 25


def test_apply_scan_settings_leaves_unspecified_fields_alone():
    """None means "don't touch this one" -- the settings dialog sends None for a field the user
    left on its mixed-values placeholder while editing several subreddits at once."""
    subreddit = make_subreddit(sort=PostSortMethod.TOP_WEEK, post_limit=10)

    subreddit.apply_scan_settings(sort=None, post_limit=None, commit=False)

    assert subreddit.post_sort_method == PostSortMethod.TOP_WEEK
    assert subreddit.post_limit == 10


def test_apply_scan_settings_stores_no_limit_as_none():
    subreddit = make_subreddit(post_limit=25)

    subreddit.apply_scan_settings(post_limit=0, commit=False)

    assert subreddit.post_limit is None


def test_switching_back_to_new_clears_the_coverage_checkpoint():
    """A top scan stamps date_last_download_utc having covered only that listing's top N posts.
    Left in place, the next /new/ scan would stop scrolling at a date nothing enumerated back to,
    skipping every post older than it."""
    subreddit = make_subreddit(sort=PostSortMethod.TOP_MONTH)

    subreddit.apply_scan_settings(sort=PostSortMethod.NEW, commit=False)

    assert subreddit.date_last_download_utc is None


def test_staying_on_new_keeps_the_coverage_checkpoint():
    subreddit = make_subreddit(sort=PostSortMethod.NEW)

    subreddit.apply_scan_settings(sort=PostSortMethod.NEW, post_limit=50, commit=False)

    assert subreddit.date_last_download_utc == CHECKPOINT


def test_switching_to_a_top_listing_keeps_the_checkpoint():
    """The checkpoint stays meaningful for the bulk-download cooldown and the Last Download
    column; it just stops being used as the scroll's stopping point."""
    subreddit = make_subreddit(sort=PostSortMethod.NEW)

    subreddit.apply_scan_settings(sort=PostSortMethod.TOP_MONTH, commit=False)

    assert subreddit.date_last_download_utc == CHECKPOINT
