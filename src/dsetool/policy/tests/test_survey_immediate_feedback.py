from dsetool.policy.behaviors.immediate_feedback import IImmediateFeedback
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.content.tests.utils import addSurvey
from euphorie.content.tests.utils import createSector
from euphorie.testing import EuphorieIntegrationTestCase
from osha.oira.content.browser.survey import EditForm
from plonetheme.nuplone.z3cform.directives import WidgetDependencyView


class ImmediateFeedbackTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING

    def test_survey_edit_field(self):
        self.loginAsPortalOwner()
        survey = addSurvey(createSector(self.portal, login="sector"))
        survey.tool_type = "inventory"
        survey.show_immediate_feedback = True

        form = EditForm(survey, self.request)
        form.update()
        widget = form.widgets["IImmediateFeedback.show_immediate_feedback"]
        self.assertEqual(widget.value, ["selected"])
        self.assertIn(
            f"{form.widgets['tool_type'].name}=inventory",
            WidgetDependencyView(widget, self.request).data_pat_depends,
        )
        self.assertFalse(IImmediateFeedback["show_immediate_feedback"].default)
        form.applyChanges({"IImmediateFeedback.show_immediate_feedback": False})
        self.assertFalse(survey.show_immediate_feedback)

    def test_upgrade(self):
        fti = self.portal.portal_types["euphorie.survey"]
        behavior = "dsetool.immediate_feedback"
        previous = tuple(name for name in fti.behaviors if name != behavior)
        fti.behaviors = previous
        setup = self.portal.portal_setup
        steps = setup.listUpgrades("dsetool.policy:default", show_old=True, simple=True)
        step = next(step for step in steps if step.dest == ("20261211000001",))
        step.doStep(setup)
        self.assertEqual(fti.behaviors, (*previous, behavior))
