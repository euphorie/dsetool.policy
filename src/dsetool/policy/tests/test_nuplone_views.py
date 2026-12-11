from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.testing import EuphorieIntegrationTestCase
from plone.dexterity.utils import createContentInContainer
from plonetheme.nuplone.skin.interfaces import NuPloneSkin
from zope.component import getMultiAdapter


class NuPloneContentViewTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING
    request_layer = NuPloneSkin

    def setUp(self):
        super().setUp()
        self.loginAsPortalOwner()
        sector = createContentInContainer(
            self.portal.sectors.nl, "euphorie.sector", title="Sector"
        )
        group = createContentInContainer(sector, "euphorie.surveygroup", title="Group")
        self.survey = createContentInContainer(
            group, "euphorie.survey", title="Inventory", tool_type="inventory"
        )

    def test_choice_option_and_recommendation(self):
        module = createContentInContainer(
            self.survey, "euphorie.module", title="Module"
        )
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

    def test_choices_and_risks_in_content_order(self):
        for portal_type in ("euphorie.module", "euphorie.profilequestion"):
            with self.subTest(portal_type=portal_type):
                parent = createContentInContainer(
                    self.survey, portal_type, title="Parent"
                )
                for child_type, title in (
                    ("euphorie.choice", "First choice"),
                    ("euphorie.module", "Submodule"),
                    ("euphorie.risk", "Risk"),
                    ("euphorie.choice", "Last choice"),
                ):
                    # Existing content can predate the current add filters.
                    createContentInContainer(
                        parent, child_type, title=title, checkConstraints=False
                    )
                view = getMultiAdapter(
                    (parent, self.get_client_request()), name="nuplone-view"
                )
                self.assertEqual(
                    [item["title"] for item in view.risks],
                    ["First choice", "Risk", "Last choice"],
                )
                self.assertIn("Last choice", view())
