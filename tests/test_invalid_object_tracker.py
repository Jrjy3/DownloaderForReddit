from DownloaderForReddit.gui.invalid_reddit_object_dialog import InvalidObjectTracker


def test_reports_an_object_once_however_many_runs_revalidate_it():
    """The reported bug: ambient browsing starts a run per scroll, each run re-validates the same
    deleted accounts, and the dialog appeared again every time."""
    tracker = InvalidObjectTracker()

    assert tracker.add(1, "deleted_user", "deleted") is True
    assert tracker.add(1, "deleted_user", "deleted") is False

    first_run = tracker.take()
    tracker.add(1, "deleted_user", "deleted")

    assert [obj.name for obj in first_run] == ["deleted_user"]
    assert tracker.take() == []


def test_reports_each_distinct_object():
    tracker = InvalidObjectTracker()

    tracker.add(1, "deleted_user", "deleted")
    tracker.add(2, "banned_user", "suspended/banned")

    reported = tracker.take()

    assert [(obj.name, obj.status) for obj in reported] == [
        ("deleted_user", "deleted"),
        ("banned_user", "suspended/banned"),
    ]


def test_take_empties_the_queue_so_the_next_run_starts_clean():
    """Regression test: the old list was only ever appended to, so each run re-showed every
    object collected since launch -- the pile of identical dialogs grew as you scrolled."""
    tracker = InvalidObjectTracker()
    tracker.add(1, "deleted_user", "deleted")

    assert len(tracker.take()) == 1
    assert tracker.take() == []
    assert len(tracker) == 0


def test_len_reflects_only_what_is_queued():
    tracker = InvalidObjectTracker()
    assert len(tracker) == 0

    tracker.add(1, "deleted_user", "deleted")

    assert len(tracker) == 1
