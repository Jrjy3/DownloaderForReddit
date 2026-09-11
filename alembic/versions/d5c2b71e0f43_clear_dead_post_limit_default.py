"""clear dead post_limit default

post_limit sat unread by every code path since the PRAW removal, so every existing row still
carries the old default of 25. The per-subreddit scan settings give it meaning again, where NULL/0
means "no limit" -- without this, enabling that feature would silently cap every already-tracked
object's scan at 25 posts.

Revision ID: d5c2b71e0f43
Revises: a1c4f7e28b90
Create Date: 2026-09-11 17:40:00.000000

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "d5c2b71e0f43"
down_revision = "a1c4f7e28b90"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("UPDATE reddit_object SET post_limit = NULL")
    op.execute("UPDATE reddit_object_list SET post_limit = NULL")


def downgrade():
    op.execute("UPDATE reddit_object SET post_limit = 25 WHERE post_limit IS NULL")
    op.execute("UPDATE reddit_object_list SET post_limit = 25 WHERE post_limit IS NULL")
