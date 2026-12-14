"""SQL mappings for inventory assessment answers."""

from euphorie.client import model
from sqlalchemy import orm
from sqlalchemy import schema
from sqlalchemy import sql
from sqlalchemy import types
from z3c.saconfig import Session


discriminator = model.SurveyTreeItem.__table__.c.type.type
if "choice" not in discriminator.values:
    discriminator.values += ("choice",)


@model.mapper_registry.mapped
class Choice(model.SurveyTreeItem):
    """A choice in an assessment's question tree."""

    __tablename__ = "choice"
    __mapper_args__ = {"polymorphic_identity": "choice"}

    id = schema.Column(
        types.Integer(),
        schema.ForeignKey("tree.id", onupdate="CASCADE", ondelete="CASCADE"),
        primary_key=True,
    )
    condition = schema.Column(types.String(512))
    options = orm.relationship(
        "Option",
        back_populates="choice",
        cascade="all, delete",
        passive_deletes=True,
    )

    @property
    def survey_state(self):
        return self.condition

    @property
    def is_visible(self):
        if not self.condition:
            return True
        options = self.condition.split("|")
        return (
            Session.query(Option)
            .join(Choice)
            .filter(Choice.session_id == self.session_id)
            .filter(Option.zodb_path.in_(options))
            .first()
            is not None
        )

    def set_options_by_zodb_path(self, paths):
        current = [option.zodb_path for option in self.options]
        changed = False
        for option in self.options[:]:
            if option.zodb_path not in paths:
                self.options.remove(option)
                Session.delete(option)
                changed = True
        for path in paths:
            if path not in current:
                self.options.append(Option(zodb_path=path))
                changed = True
        return changed


@model.mapper_registry.mapped
class Option(model.BaseObject):
    """An option selected for a particular choice."""

    __tablename__ = "option"

    id = schema.Column(types.Integer(), primary_key=True, autoincrement=True)
    choice_id = schema.Column(
        types.Integer(),
        schema.ForeignKey("choice.id", onupdate="CASCADE", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    zodb_path = schema.Column(types.String(512), nullable=False)
    choice = orm.relationship(Choice, back_populates="options")


def count_choices(module_ids):
    """Count unconditional choices, including postponed ones as answered."""
    answered = sql.or_(Choice.postponed.is_(True), Choice.options.any())
    return (
        Session.query(
            sql.func.count(Choice.id), sql.func.count(sql.case((answered, 1)))
        )
        .filter(Choice.parent_id.in_(module_ids), Choice.condition.is_(None))
        .one()
    )


def _visible_question_filter():
    tree = model.SurveyTreeItem.__table__
    choice = Choice.__table__
    option = Option.__table__
    answered = tree.alias("answered_choice")

    # Match a whole option path in a pipe-separated list. REPLACE treats
    # characters such as "_" and "%" in paths literally on both SQL backends.
    conditions = "|" + choice.c.condition + "|"
    selected_path = "|" + option.c.zodb_path + "|"
    selected = (
        sql.select(option.c.id)
        .select_from(option.join(answered, option.c.choice_id == answered.c.id))
        .where(
            answered.c.session_id == tree.c.session_id,
            sql.func.replace(conditions, selected_path, "") != conditions,
        )
        .correlate(tree, choice)
        .exists()
    )
    hidden_choice = (
        sql.select(choice.c.id)
        .where(choice.c.id == tree.c.id, choice.c.condition != "", ~selected)
        .correlate(tree)
        .exists()
    )
    return ~hidden_choice


VISIBLE_QUESTION_FILTER = _visible_question_filter()
