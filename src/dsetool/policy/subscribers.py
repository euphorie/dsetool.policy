from dsetool.policy.model import Choice
from dsetool.policy.model import Option
from sqlalchemy import orm
from sqlalchemy import sql
from z3c.saconfig import Session


def copy_choice_answers(session, event):
    """Keep selected options in the same profile when a session is rebuilt."""
    original = orm.aliased(Choice)
    answers = (
        sql.select(Choice.id, Option.zodb_path)
        .select_from(Choice)
        .join(
            original,
            sql.and_(
                original.zodb_path == Choice.zodb_path,
                original.profile_index == Choice.profile_index,
            ),
        )
        .join(Option, Option.choice_id == original.id)
        .where(
            original.session_id == event.original.id,
            Choice.session_id == session.id,
        )
    )
    Session.execute(
        Option.__table__.insert().from_select(["choice_id", "zodb_path"], answers)
    )
