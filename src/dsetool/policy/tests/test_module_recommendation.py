from dsetool.policy.browser.report import ReportInventory
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.content.browser.module import EditForm
from euphorie.content.tests.utils import addSurvey
from euphorie.content.tests.utils import createSector
from euphorie.testing import EuphorieIntegrationTestCase
from plone.dexterity.utils import createContentInContainer
from plonetheme.nuplone.z3cform.widget import WysiwygWidget


class ModuleRecommendationTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING

    def test_edit_and_report(self):
        self.loginAsPortalOwner()
        survey = addSurvey(createSector(self.portal, login="sector"))
        module = createContentInContainer(survey, "euphorie.module", title="Storage")
        report = ReportInventory(survey, self.request)
        self.assertIn("Storage", report.get_intro(module))
        module.recommendation = "<p>Existing recommendation</p>"

        form = EditForm(module, self.request)
        form.update()
        field = "IModuleRecommendation.recommendation"
        widget = form.widgets[field]
        self.assertIsInstance(widget, WysiwygWidget)
        self.assertEqual(widget.value, module.recommendation)
        fields = list(form.fields)
        self.assertEqual(fields[fields.index("description") + 1], field)

        text = "<p>Keep containers closed.</p>"
        form.applyChanges({field: text})
        self.assertEqual(module.recommendation, text)
        self.assertIn(text, report.get_intro(module))

    def test_upgrade(self):
        fti = self.portal.portal_types["euphorie.module"]
        behavior = "dsetool.module_recommendation"
        previous = tuple(name for name in fti.behaviors if name != behavior)
        fti.behaviors = previous
        setup = self.portal.portal_setup
        steps = setup.listUpgrades("dsetool.policy:default", show_old=True, simple=True)
        step = next(step for step in steps if step.dest == ("20261211000002",))
        step.doStep(setup)
        self.assertEqual(fti.behaviors, (*previous, behavior))
