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


class InvalidRedditObjectDialog(QDialog, Ui_InvalidRedditObjectDialog):
    def __init__(self, invalid_ros: list):
        QDialog.__init__(self)
        self.setupUi(self)
        self.invalid_ros = invalid_ros
        self.checkbox_list: list[QCheckBox] = []
        self.button_box.accepted.connect(self.close)
        self.setup_decision_box()
        self.select_all_checkbox.toggled.connect(self.toggle_all)

    def setup_decision_box(self):
        for ro in self.invalid_ros:
            item = QListWidgetItem()
            widget = QWidget()
            box = QHBoxLayout()
            box.addWidget(QLabel(ro.name))
            checkbox = QCheckBox("")
            checkbox.toggled.connect(lambda x, ro=ro: setattr(ro, "remove", x))
            self.checkbox_list.append(checkbox)
            box.addWidget(checkbox)
            box.addWidget(QLabel(ro.status))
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
