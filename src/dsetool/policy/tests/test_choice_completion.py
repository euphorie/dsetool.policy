from dsetool.policy.model import Choice
from dsetool.policy.model import Option
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from dsetool.policy.tests.test_navigation_view import createSurvey
from euphorie.client import model
from euphorie.testing import EuphorieIntegrationTestCase


class ChoiceCompletionTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING

    def setUp(self):
        super().setUp()
        self.survey = createSurvey()
        self.module = self.survey.addChild(
            model.Module(title="Module", module_id="1", zodb_path="1")
        )

    def test_choice_only(self):
        choice = self.module.addChild(Choice(title="Question", zodb_path="1/1"))
        self.module.addChild(
            Choice(title="Follow-up", zodb_path="1/2", condition="1/1/yes")
        )
        self.assertEqual(self.survey.completion_percentage, 0)
        choice.options = [Option(zodb_path="1/1/yes"), Option(zodb_path="1/1/other")]
        self.assertEqual(self.survey.completion_percentage, 100)

    def test_choices_and_risks(self):
        self.module.addChild(
            model.Risk(title="Risk", risk_id="1", zodb_path="1/1", identification="yes")
        )
        self.module.addChild(Choice(title="Postponed", zodb_path="1/2", postponed=True))
        self.module.addChild(Choice(title="Unanswered", zodb_path="1/3"))
        skipped = self.survey.addChild(
            model.Module(
                title="Skipped", module_id="2", zodb_path="2", skip_children=True
            )
        )
        skipped.addChild(Choice(title="Skipped question", zodb_path="2/1"))
        self.assertEqual(self.survey.completion_percentage, 67)
