from dsetool.policy.model import Choice
from dsetool.policy.model import Option
from dsetool.policy.setuphandlers import post_install
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from dsetool.policy.tests.test_navigation_view import createSurvey
from euphorie.client import model
from sqlalchemy import inspect

import unittest


class InventoryTableTests(unittest.TestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING

    def upgrade(self):
        setup = self.layer["portal"].portal_setup
        steps = setup.listUpgrades("dsetool.policy:default", show_old=True, simple=True)
        next(step for step in steps if step.dest == ("20261211000005",)).doStep(setup)

    def test_install_creates_missing_tables(self):
        connection = model.Session().connection()
        Option.__table__.drop(connection)
        Choice.__table__.drop(connection)
        post_install(self.layer["portal"].portal_setup)
        self.assertTrue(inspect(connection).has_table("choice"))
        self.assertTrue(inspect(connection).has_table("option"))

    def test_upgrade_completes_partial_schema_and_preserves_answers_on_rerun(self):
        survey = createSurvey()
        choice = survey.addChild(Choice(title="Choice", zodb_path="1"))
        model.Session.flush()
        choice_id = choice.id
        Option.__table__.drop(model.Session().connection())
        self.upgrade()
        choice.set_options_by_zodb_path(["1/yes"])
        model.Session.flush()
        self.upgrade()
        model.Session.expunge_all()
        saved_choice = model.Session.get(model.SurveyTreeItem, choice_id)
        self.assertIsInstance(saved_choice, Choice)
        self.assertEqual([o.zodb_path for o in saved_choice.options], ["1/yes"])
