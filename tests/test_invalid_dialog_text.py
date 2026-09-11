from DownloaderForReddit.gui.invalid_reddit_object_dialog import explanation_text


def test_says_what_ticking_a_box_does():
    """The original wording asked how you'd like to "handle" these objects and then showed an
    unlabelled checkbox, leaving the consequence to guesswork."""
    text = explanation_text(rename_folders=False)

    assert "remove that one from your download lists" in text


def test_makes_clear_nothing_is_deleted_from_the_database():
    """The fear this text has to answer: these rows are kept deliberately, for their history."""
    text = explanation_text(rename_folders=False)

    assert "Nothing is deleted from the database" in text
    assert "history are kept" in text


def test_says_what_happens_if_you_leave_a_box_unticked():
    assert "unticked to keep it exactly as it is" in explanation_text(
        rename_folders=False
    )


def test_mentions_folder_renaming_only_when_that_setting_is_on():
    assert "renamed on disk" not in explanation_text(rename_folders=False)
    assert "renamed on disk" in explanation_text(rename_folders=True)
