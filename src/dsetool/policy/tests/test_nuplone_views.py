from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.testing import EuphorieIntegrationTestCase
from plone.dexterity.utils import createContentInContainer
from plonetheme.nuplone.skin.interfaces import NuPloneSkin
from zope.component import getMultiAdapter


class NuPloneContentViewTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING
    request_layer = NuPloneSkin

    def test_choice_option_and_recommendation(self):
        self.loginAsPortalOwner()
        sector = createContentInContainer(
            self.portal.sectors.nl, "euphorie.sector", title="Sector"
        )
        group = createContentInContainer(sector, "euphorie.surveygroup", title="Group")
        survey = createContentInContainer(
            group, "euphorie.survey", title="Inventory", tool_type="inventory"
        )
        module = createContentInContainer(survey, "euphorie.module", title="Module")
        choice = createContentInContainer(module, "euphorie.choice", title="Choice")
        option = createContentInContainer(choice, "euphorie.option", title="Option A")
        recommendation = createContentInContainer(
            option,
            "euphorie.recommendation",
            title="Ventilation",
            text="<p>Use ventilation</p>",
        )
        request = self.get_client_request()
        view = getMultiAdapter((choice, request), name="nuplone-view")
        self.assertEqual(
            view.options,
            [{"id": option.id, "url": option.absolute_url(), "title": "Option A"}],
        )
        for context, title in (
            (choice, "Option A"),
            (option, "Ventilation"),
            (recommendation, "<p>Use ventilation</p>"),
        ):
            with self.subTest(context=context.portal_type):
                view = getMultiAdapter((context, request), name="nuplone-view")
                self.assertIn(title, view())
