from dsetool.policy.content.choice import Choice
from dsetool.policy.model import Choice as ChoiceItem
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from dsetool.policy.tests.test_navigation_view import createSurvey
from euphorie.client.profile import AddToTree
from euphorie.client.update import treeChanges
from euphorie.testing import EuphorieIntegrationTestCase
from types import SimpleNamespace


class ChoiceTreeItemTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING

    def test_choice(self):
        node = Choice("question", title="Question")
        node.condition = []
        item = AddToTree(createSurvey(), node)
        self.assertIsInstance(item, ChoiceItem)
        self.assertEqual(item.title, "Question")
        self.assertFalse(item.postponed)
        self.assertIsNone(item.condition)

    def test_conditional_choice(self):
        node = Choice("follow-up", title="Follow-up")
        option = SimpleNamespace(getPhysicalPath=lambda: ("survey", "1", "2", "yes"))
        node.condition = [SimpleNamespace(to_object=option)]
        item = AddToTree(createSurvey(), node)
        self.assertEqual(item.condition, "1/2/yes")

    def test_choice_updates(self):
        session = createSurvey()
        node = Choice("follow-up", title="Follow-up")
        node.portal_type = "euphorie.choice"
        node.getPhysicalPath = lambda: ("survey", "follow-up")
        survey = SimpleNamespace(
            values=lambda: [node], getPhysicalPath=lambda: ("survey",)
        )
        option = SimpleNamespace(getPhysicalPath=lambda: ("survey", "1", "2", "yes"))
        node.condition = [SimpleNamespace(to_object=option)]
        self.assertEqual(treeChanges(session, survey), {("follow-up", "choice", "add")})
        AddToTree(session, node)
        self.assertEqual(treeChanges(session, survey), set())

        node.condition = []
        self.assertEqual(
            treeChanges(session, survey), {("follow-up", "choice", "modified")}
        )
        survey.values = lambda: []
        self.assertEqual(
            treeChanges(session, survey), {("follow-up", "choice", "remove")}
        )
