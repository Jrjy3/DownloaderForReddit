"""Per-subreddit scan settings: which listing an explicit download scans (New, Hot, Top of the
month, ...) and how many posts it takes from it.

Subreddits only. A user's listing is always scanned as /submitted/?sort=new, since a user scan's
whole job is "everything posted since the last scan" -- see DownloadRunner.get_user_submissions.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QSpinBox,
    QVBoxLayout,
)

from ..database.model_enums import PostSortMethod
from ..database.models import Subreddit
from ..utils import injector

MIXED_LABEL = "(leave unchanged)"
MAX_POST_LIMIT = 500
DEFAULT_POST_LIMIT = 25


class SubredditSettingsDialog(QDialog):
    """Edits post_sort_method/post_limit for one or more subreddits at once. Takes ids, not
    Subreddit instances: the list model's session may be closed and replaced between the menu
    being built and this dialog being accepted (same reason as toggle_download_enabled)."""

    def __init__(self, subreddit_ids, parent=None):
        super().__init__(parent=parent)
        self.subreddit_ids = list(subreddit_ids)
        self.db = injector.get_database_handler()

        names, sorts, limits = self._load_current_values()
        self.setWindowTitle(
            f"r/{names[0]} Settings"
            if len(names) == 1
            else f"{len(self.subreddit_ids)} Subreddits Settings"
        )

        self.sort_combo = QComboBox()
        for method in PostSortMethod:
            self.sort_combo.addItem(method.display_name.title(), method)
        if len(sorts) == 1:
            self.sort_combo.setCurrentIndex(self.sort_combo.findData(next(iter(sorts))))
        else:
            self.sort_combo.insertItem(0, MIXED_LABEL, None)
            self.sort_combo.setCurrentIndex(0)

        self.limit_check = QCheckBox("Limit posts per download")
        self.limit_spin = QSpinBox()
        self.limit_spin.setRange(1, MAX_POST_LIMIT)
        self.limit_spin.setSuffix(" posts")
        if len(limits) == 1:
            limit = next(iter(limits))
            self.limit_check.setChecked(bool(limit))
            self.limit_spin.setValue(limit or DEFAULT_POST_LIMIT)
        else:
            # Tristate only while values differ -- partially checked means "leave each subreddit's
            # own limit alone", and the user can't get back to it once they've chosen.
            self.limit_check.setTristate(True)
            self.limit_check.setCheckState(Qt.CheckState.PartiallyChecked)
            self.limit_spin.setValue(DEFAULT_POST_LIMIT)
        self.limit_check.stateChanged.connect(self.sync_limit_spin)
        self.sync_limit_spin()

        form = QFormLayout()
        form.addRow("Download posts from:", self.sort_combo)
        form.addRow(self.limit_check, self.limit_spin)

        explanation = QLabel(
            "The limit counts posts, not files -- a gallery post with 10 images counts once, and "
            "all 10 images are still downloaded. Posts already downloaded still count toward the "
            "limit, so 'Top Month, 25 posts' means that listing's top 25, not 25 new ones."
        )
        explanation.setWordWrap(True)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout()
        layout.addLayout(form)
        layout.addWidget(explanation)
        layout.addWidget(buttons)
        self.setLayout(layout)

    def _load_current_values(self):
        with self.db.get_scoped_session() as session:
            subreddits = [
                subreddit
                for subreddit in (
                    session.query(Subreddit).get(sub_id)
                    for sub_id in self.subreddit_ids
                )
                if subreddit is not None
            ]
            names = [subreddit.name for subreddit in subreddits]
            # Rows predating this feature can carry NULL/0, both meaning "no limit", and a NULL
            # sort method means the default listing.
            sorts = {
                subreddit.post_sort_method or PostSortMethod.NEW
                for subreddit in subreddits
            }
            limits = {subreddit.post_limit or 0 for subreddit in subreddits}
        return names, sorts, limits

    def sync_limit_spin(self):
        self.limit_spin.setEnabled(
            self.limit_check.checkState() == Qt.CheckState.Checked
        )

    @property
    def selected_sort(self):
        """None when the selection had differing sorts and the user left that alone."""
        return self.sort_combo.currentData()

    @property
    def selected_post_limit(self):
        """None means leave each subreddit's existing limit alone; 0 means no limit."""
        state = self.limit_check.checkState()
        if state == Qt.CheckState.PartiallyChecked:
            return None
        if state == Qt.CheckState.Unchecked:
            return 0
        return self.limit_spin.value()

    def accept(self):
        sort = self.selected_sort
        post_limit = self.selected_post_limit
        with self.db.get_scoped_session() as session:
            for sub_id in self.subreddit_ids:
                subreddit = session.query(Subreddit).get(sub_id)
                if subreddit is None:
                    continue
                subreddit.apply_scan_settings(
                    sort=sort, post_limit=post_limit, commit=False
                )
            session.commit()
        super().accept()
