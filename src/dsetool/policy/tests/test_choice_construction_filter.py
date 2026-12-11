from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.testing import EuphorieIntegrationTestCase
from plone.dexterity.utils import createContentInContainer


class ChoiceConstructionFilterTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING

    def test_allowed_content_types(self):
        self.loginAsPortalOwner()
        sector = createContentInContainer(
            self.portal.sectors.nl, "euphorie.sector", title="Sector"
        )
        group = createContentInContainer(sector, "euphorie.surveygroup", title="Group")
        for tool_type, allowed in (
            ("inventory", True),
            ("classic", False),
            ("retired-tool-type", False),
        ):
            with self.subTest(tool_type=tool_type):
                survey = createContentInContainer(
                    group, "euphorie.survey", title=tool_type, tool_type=tool_type
                )
                module = createContentInContainer(
                    survey, "euphorie.module", title="Module"
                )
                types = [fti.id for fti in module.allowedContentTypes()]
                self.assertEqual("euphorie.choice" in types, allowed)
