from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidgetItem,
    QWidget,
)

from ..guiresources.invalid_reddit_object_dialog_auto import (
    Ui_InvalidRedditObjectDialog,
)


def explanation_text(rename_folders: bool) -> str:
    """What ticking a box actually does. The original text asked "How would you like to handle
    these?" and then offered an unlabelled checkbox, which says nothing about the consequence --
    and the consequence is easy to fear: it is *not* a delete. Checking a box drops the object's
    list memberships (see DownloaderForRedditGUI.remove_problem_reddit_object); the object row,
    its posts, its content and its download history all stay in the database.
    """
    rename_note = (
        "<p>Download folders for deleted users will also be renamed on disk, because "
        '"Rename invalidated download folders" is turned on in settings.</p>'
        if rename_folders
        else ""
    )
    return (
        "<html><body>"
        "<p>These users/subreddits can no longer be reached on reddit &mdash; they have been "
        "deleted, or banned/suspended.</p>"
        "<p><b>Tick a box to remove that one from your download lists.</b> It stops being "
        "downloaded and disappears from the list view. Nothing is deleted from the database: its "
        "posts, downloaded content and history are kept, and you can add it back later.</p>"
        "<p>Leave a box unticked to keep it exactly as it is.</p>"
        f"{rename_note}"
        "</body></html>"
    )


class InvalidRedditObjectDialog(QDialog, Ui_InvalidRedditObjectDialog):
    def __init__(self, invalid_ros: list, rename_folders: bool = False):
        QDialog.__init__(self)
        self.setupUi(self)
        self.invalid_ros = invalid_ros
        self.checkbox_list: list[QCheckBox] = []
        self.label.setText(explanation_text(rename_folders))
        self.select_all_checkbox.setText("Select all")
        self.button_box.accepted.connect(self.close)
        self.setup_header()
        self.setup_decision_box()
        self.select_all_checkbox.toggled.connect(self.toggle_all)

    def setup_header(self):
        """Two columns, matching the rows below: what the tick does on the left, reason right.

        Not three columns with the name separate from its checkbox -- stretch factors only share
        out *spare* space, so with names of differing widths the checkboxes never lined up under
        their own heading.
        """
        header = QWidget()
        box = QHBoxLayout()
        box.setContentsMargins(6, 0, 6, 0)
        box.addWidget(QLabel("<b>Tick to remove from your lists</b>"), 1)
        box.addWidget(QLabel("<b>Reason</b>"), 0, Qt.AlignmentFlag.AlignRight)
        header.setLayout(box)
        self.decision_box.insertWidget(0, header)

    def setup_decision_box(self):
        for ro in self.invalid_ros:
            item = QListWidgetItem()
            widget = QWidget()
            box = QHBoxLayout()
            # The name is the checkbox's own label, so there's no doubt which box belongs to
            # which object however long the name is.
            checkbox = QCheckBox(ro.name)
            checkbox.toggled.connect(lambda x, ro=ro: setattr(ro, "remove", x))
            self.checkbox_list.append(checkbox)
            box.addWidget(checkbox, 1)
            box.addWidget(QLabel(ro.status), 0, Qt.AlignmentFlag.AlignRight)
            widget.setLayout(box)
            item.setSizeHint(widget.sizeHint())
            self.decision_list.addItem(item)
            self.decision_list.setItemWidget(item, widget)

    def toggle_all(self, checked):
        for checkbox in self.checkbox_list:
            checkbox.setChecked(checked)


class InvalidObject:
    def __init__(self, name, id_, status):
        self.name = name
        self.id = id_
        self.status = status
        self.remove = False


class InvalidObjectTracker:
    """Queues invalid/forbidden objects for the post-run dialog, each one at most once per app run.

    Ambient browsing starts a download run on every scroll-triggered scan, and each run
    re-validates the objects it touches -- so an account that's been deleted on reddit but kept in
    the database for its history would otherwise raise the dialog again on every single run.
    """

    def __init__(self) -> None:
        self._pending: list[InvalidObject] = []
        self._reported_ids: set[int] = set()

    def add(self, id_, name, status) -> bool:
        """Queues the object unless it's already been reported this run. Returns whether it was
        queued, so callers can skip logging a repeat."""
        if id_ in self._reported_ids:
            return False
        self._reported_ids.add(id_)
        self._pending.append(InvalidObject(name, id_, status))
        return True

    def take(self) -> list[InvalidObject]:
        """Returns the queued objects and empties the queue -- called however the run ends, so a
        disabled dialog doesn't leave a backlog that surfaces later."""
        pending = self._pending
        self._pending = []
        return pending

    def __len__(self):
        return len(self._pending)
