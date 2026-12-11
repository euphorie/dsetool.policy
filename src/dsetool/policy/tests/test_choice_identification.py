from dsetool.policy.browser.choice import IdentificationFeedbackView
from dsetool.policy.browser.choice import IdentificationView
from dsetool.policy.interfaces import IDSEToolPolicyClientLayer
from dsetool.policy.model import Choice
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from dsetool.policy.tests.test_navigation_view import createSurvey
from dsetool.policy.tests.test_navigation_view import TraversedSession
from euphorie.client import model
from euphorie.testing import EuphorieIntegrationTestCase
from types import SimpleNamespace
from unittest.mock import patch
from zope.component import getMultiAdapter


class ChoiceIdentificationTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING
    request_layer = IDSEToolPolicyClientLayer

    def setUp(self):
        super().setUp()
        session = createSurvey()
        self.choice = session.addChild(Choice(title="Choice", zodb_path="1"))
        self.choice.absolute_url = lambda: "http://nohost/survey/1"
        self.traversed = TraversedSession(session)
        self.context = self.choice.__of__(self.traversed)
        self.content_choice = SimpleNamespace(allow_multiple_options=True)
        recommendation = SimpleNamespace(
            portal_type="euphorie.recommendation", text="<p>Use gloves</p>"
        )
        self.traversed.restrictedTraverse = lambda path: (
            self.content_choice
            if path == ["1"]
            else SimpleNamespace(values=lambda: [recommendation])
        )
        self.helpers = SimpleNamespace(
            can_inspect_session=True,
            can_edit_session=True,
            traversed_session=self.traversed,
            redirectOnSurveyUpdate=lambda: False,
            _survey=SimpleNamespace(language="en"),
        )
        helpers = patch.object(IdentificationView, "webhelpers", self.helpers)
        helpers.start()
        self.addCleanup(helpers.stop)

    def view(self, name="identification"):
        return getMultiAdapter((self.context, self.get_client_request()), name=name)

    def test_submit_and_show_feedback(self):
        form = self.view()
        self.assertIsInstance(form, IdentificationView)
        form.request.method = "POST"
        form.request.form.update(answer="1/yes", next=["feedback"])
        form()
        self.assertEqual(
            form.request.response.getHeader("Location"),
            "http://nohost/survey/1/@@identification_feedback",
        )
        model.Session.flush()
        feedback = self.view("identification_feedback")
        self.assertIsInstance(feedback, IdentificationFeedbackView)
        self.assertEqual(feedback.selected, ["1/yes"])
        self.assertEqual(feedback.recommendations, ["<p>Use gloves</p>"])

    def test_skip_preserves_previous_answer(self):
        self.choice.set_options_by_zodb_path(["1/yes"])
        model.Session.flush()
        model.Session.expire(self.choice, ["options"])
        self.traversed.session.addChild(Choice(title="Next", zodb_path="2"))
        form = self.view()
        form.request.method = "POST"
        form.request.form.update(answer="postponed", next=["skip"])
        form()
        self.assertEqual(
            form.request.response.getHeader("Location"),
            "http://nohost/survey/2/@@identification",
        )
        self.assertEqual(self.view().selected, ["1/yes"])

    def test_feedback_without_recommendations_advances(self):
        self.traversed.session.addChild(Choice(title="Next", zodb_path="2"))
        feedback = self.view("identification_feedback")
        feedback()
        self.assertEqual(
            feedback.request.response.getHeader("Location"),
            "http://nohost/survey/2/@@identification",
        )
