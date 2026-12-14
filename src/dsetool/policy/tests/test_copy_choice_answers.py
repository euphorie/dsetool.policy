from dsetool.policy.model import Choice
from dsetool.policy.model import Option
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from dsetool.policy.tests.test_navigation_view import createSurvey
from euphorie.client import model
from euphorie.testing import EuphorieIntegrationTestCase
from unittest.mock import patch
from z3c.saconfig import Session


class CopyChoiceAnswersTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING

    def test_copy_answers_by_path_and_profile(self):
        original = createSurvey()
        rebuilt = model.SurveySession(
            title="Rebuilt", zodb_path=original.zodb_path, account=original.account
        )
        Session.add(rebuilt)
        for index, answers in enumerate((["yes", "other"], ["no"])):
            original.addChild(
                Choice(
                    title="Question",
                    zodb_path="1/2",
                    profile_index=index,
                    options=[Option(zodb_path=f"1/2/{answer}") for answer in answers],
                )
            )
        for index in range(3):
            rebuilt.addChild(
                Choice(title="Question", zodb_path="1/2", profile_index=index)
            )
        rebuilt.addChild(Choice(title="New question", zodb_path="1/3"))
        Session.flush()

        with patch.object(model, "getSite"):
            rebuilt.copySessionData(original)

        self.assertEqual(
            [
                sorted(option.zodb_path for option in item.options)
                for item in rebuilt.children()
            ],
            [["1/2/other", "1/2/yes"], ["1/2/no"], [], []],
        )
