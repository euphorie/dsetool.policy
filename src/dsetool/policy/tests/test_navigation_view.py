from Acquisition import Implicit
from dsetool.policy.browser.risk import RiskIdentificationView
from dsetool.policy.interfaces import IDSEToolPolicyClientLayer
from dsetool.policy.model import Choice
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.client import model
from euphorie.client.adapters.session_traversal import ITraversedSurveySession
from euphorie.client.browser.risk import IdentificationView
from euphorie.client.interfaces import IClientSkinLayer
from euphorie.testing import EuphorieIntegrationTestCase
from lxml import html
from osha.oira.client.browser.module import OSHAIdentificationView
from zope.component import getMultiAdapter
from zope.interface import alsoProvides
from zope.interface import implementer


@implementer(ITraversedSurveySession)
class TraversedSession(Implicit):
    def __init__(self, session):
        self.session = session

    def absolute_url(self):
        return "http://nohost/survey"


def createSurvey():
    session = model.Session()
    account = model.Account(loginname="jane", password="secret")
    session.add(account)
    survey = model.SurveySession(
        title="Session",
        zodb_path="survey",
        account=account,
    )
    session.add(survey)
    return survey


class NavigationViewTestCase(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING
    request_layer = IDSEToolPolicyClientLayer

    def view(self, item, survey):
        context = item.__of__(TraversedSession(survey))
        return getMultiAdapter((context, self.get_client_request()), name="navigation")


class FindNextQuestionTests(NavigationViewTestCase):
    def test_conditional_choice_in_both_directions(self):
        survey = createSurvey()
        before = survey.addChild(Choice(title="Before", zodb_path="1"))
        conditional = survey.addChild(
            Choice(title="Conditional", zodb_path="2", condition="1/yes")
        )
        after = survey.addChild(Choice(title="After", zodb_path="3"))

        self.assertIs(self.view(before, survey).next_question, after)
        self.assertIs(self.view(after, survey).previous_question, before)

        before.set_options_by_zodb_path(["1/yes"])
        self.assertIs(self.view(before, survey).next_question, conditional)
        self.assertIs(self.view(after, survey).previous_question, conditional)

    def test_module_and_risk_navigation_use_only_matching_answers_in_this_session(self):
        survey = createSurvey()
        source = survey.addChild(Choice(title="Equipment", zodb_path="1"))
        module = survey.addChild(
            model.Module(
                title="Room", module_id="2", zodb_path="2", has_description=True
            )
        )
        conditional = survey.addChild(
            Choice(title="Follow-up", zodb_path="3", condition="1/chair|1/desk_top")
        )
        risk = survey.addChild(model.Risk(title="Risk", zodb_path="4"))
        other = model.SurveySession(
            title="Other", zodb_path="survey", account=survey.account
        )
        other_source = other.addChild(Choice(title="Equipment", zodb_path="1"))
        other_source.set_options_by_zodb_path(["1/chair"])
        source.set_options_by_zodb_path(["1/desk", "1/deskXtop"])

        def identification(item):
            context = item.__of__(TraversedSession(survey).__of__(self.portal))
            return getMultiAdapter(
                (context, self.get_client_request()), name="identification"
            )

        self.assertIs(identification(module).next_question, risk)
        self.assertIs(identification(risk).previous_question, module)
        source.set_options_by_zodb_path(["1/desk_top"])
        self.assertIs(identification(module).next_question, conditional)
        self.assertIs(identification(risk).previous_question, conditional)

    def test_choice_feedback_redirect(self):
        survey = createSurvey()
        choice = survey.addChild(Choice(title="Choice", zodb_path="1"))
        choice.absolute_url = lambda: "http://nohost/survey/1"
        view = self.view(choice, survey)
        view.proceed_to_next({"next": ["feedback"]})
        self.assertEqual(
            view.request.response.getHeader("Location"),
            "http://nohost/survey/1/@@identification_feedback",
        )

    def test_module_identification_uses_osha_template(self):
        module = model.Module(title="Module", zodb_path="1")
        view = getMultiAdapter(
            (module, self.get_client_request()), name="identification"
        )
        self.assertIsInstance(view, OSHAIdentificationView)
        self.assertEqual(
            view.template.filename, OSHAIdentificationView.template.filename
        )

    def test_risk_form_refreshes_the_step_navigation(self):
        risk = model.Risk(title="Risk", zodb_path="1")
        request = self.get_client_request()
        view = getMultiAdapter((risk, request), name="identification")
        form = html.parse(view.template.filename).xpath("//form")[0]
        self.assertIn("source: #steps; target: #steps", form.get("data-pat-inject"))

        risk.is_custom_risk = True
        self.assertEqual(view.template.filename, view.custom_risk_template.filename)

    def test_risk_navigation_uses_the_client_layer(self):
        survey = createSurvey()
        risk = survey.addChild(model.Risk(title="Risk", zodb_path="1"))
        choice = survey.addChild(Choice(title="Choice", zodb_path="2"))
        context = risk.__of__(TraversedSession(survey))
        request = self.get_client_request()
        view = getMultiAdapter((context, request), name="identification")
        self.assertIsInstance(view, RiskIdentificationView)
        view.proceed_to_next({"next": "skip"})
        path = "/".join(choice.short_path)
        self.assertEqual(
            request.response.getHeader("Location"),
            f"http://nohost/survey/{path}/@@identification",
        )

        request = self.request.clone()
        alsoProvides(request, IClientSkinLayer)
        view = getMultiAdapter((context, request), name="identification")
        self.assertIs(view.proceed_to_next.__func__, IdentificationView.proceed_to_next)

    def testSingleQuestion(self):
        survey = createSurvey()
        child = Choice(title="Choice", zodb_path="1")
        survey.addChild(child)
        self.assertTrue(self.view(child, survey).next_question is None)

    def test_Question_at_same_level_as_module(self):
        survey = createSurvey()
        child = Choice(title="Choice", zodb_path="1")
        survey.addChild(child)
        sister = Choice(title="Choice", zodb_path="2")
        survey.addChild(sister)
        self.assertTrue(self.view(child, survey).next_question is sister)

    def testQuestionIsNextModule(self):
        survey = createSurvey()
        mod1 = model.Module(title="Module 1", module_id="1", zodb_path="1")
        survey.addChild(mod1)
        c1 = Choice(title="Choice 1", zodb_path="1/2")
        mod1.addChild(c1)
        mod2 = model.Module(
            title="Module 2", module_id="2", zodb_path="2", has_description=True
        )
        survey.addChild(mod2)
        self.assertTrue(self.view(c1, survey).next_question is mod2)

    def testSkipChildren(self):
        survey = createSurvey()
        mod1 = model.Module(
            title="Module 1", module_id="1", zodb_path="1", skip_children=True
        )
        survey.addChild(mod1)
        c1 = Choice(title="Choice 1", zodb_path="1/1", has_description=True)
        mod1.addChild(c1)
        mod2 = model.Module(
            title="Module 2", module_id="2", zodb_path="2", has_description=True
        )
        survey.addChild(mod2)
        self.assertTrue(self.view(mod1, survey).next_question is mod2)

    def test_ignore_module_without_description(self):
        survey = createSurvey()
        mod1 = model.Module(title="Module 1", module_id="1", zodb_path="1")
        survey.addChild(mod1)
        c1 = Choice(title="Choice 1", zodb_path="1/1")
        mod1.addChild(c1)
        mod2 = model.Module(
            title="Module 2", module_id="2", zodb_path="2", has_description=False
        )
        survey.addChild(mod2)
        mod3 = model.Module(
            title="Module 3", module_id="3", zodb_path="3", has_description=True
        )
        survey.addChild(mod3)
        self.assertTrue(self.view(c1, survey).next_question is mod3)


class FindPreviousQuestionTests(NavigationViewTestCase):
    def testSingleQuestion(self):
        survey = createSurvey()
        child = Choice(title="Choice", zodb_path="1")
        survey.addChild(child)
        self.assertTrue(self.view(child, survey).previous_question is None)

    def testQuestionAtSameModule(self):
        survey = createSurvey()
        child = Choice(title="Choice 1", zodb_path="1")
        survey.addChild(child)
        sister = Choice(title="Choice 2", zodb_path="2")
        survey.addChild(sister)
        self.assertTrue(self.view(sister, survey).previous_question is child)

    def testQuestionAtPreviousModule(self):
        survey = createSurvey()
        mod1 = model.Module(title="Module 1", module_id="1", zodb_path="1")
        survey.addChild(mod1)
        c1 = Choice(title="Choice 1", zodb_path="1/1")
        mod1.addChild(c1)
        mod2 = model.Module(title="Module 2", module_id="2", zodb_path="2")
        survey.addChild(mod2)
        self.assertTrue(self.view(mod2, survey).previous_question is c1)

    def testQuestionAtPreviousModuleWithSkippedChildren(self):
        survey = createSurvey()
        mod1 = model.Module(
            title="Module 1",
            module_id="1",
            zodb_path="1",
            has_description=True,
            skip_children=True,
        )
        survey.addChild(mod1)
        c1 = Choice(title="Choice 1", zodb_path="1/1")
        mod1.addChild(c1)
        mod2 = model.Module(title="Module 2", module_id="2", zodb_path="2")
        survey.addChild(mod2)
        self.assertTrue(self.view(mod2, survey).previous_question is mod1)

    def test_skip_module_without_description(self):
        survey = createSurvey()
        mod1 = model.Module(
            title="Module 1", module_id="1", zodb_path="1", has_description=True
        )
        survey.addChild(mod1)
        c1 = Choice(title="Choice 1", zodb_path="1/1")
        mod1.addChild(c1)
        mod2 = model.Module(
            title="Module 2", module_id="2", zodb_path="2", has_description=False
        )
        survey.addChild(mod2)
        mod3 = model.Module(title="Module 3", module_id="3", zodb_path="3")
        survey.addChild(mod3)
        self.assertTrue(self.view(mod3, survey).previous_question is c1)
