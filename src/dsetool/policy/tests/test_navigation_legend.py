from dsetool.policy.interfaces import IDSEToolPolicyClientLayer
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.client.browser.webhelpers import WebHelpers
from euphorie.content.survey import ISurvey
from euphorie.testing import EuphorieIntegrationTestCase
from OFS.SimpleItem import SimpleItem
from zope.component import getMultiAdapter
from zope.interface import alsoProvides


class NavigationLegendTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING
    request_layer = IDSEToolPolicyClientLayer

    def legend(self, context):
        view = getMultiAdapter((context, self.get_client_request()), name="webhelpers")
        return view.navigation_tree_legend

    def test_inventory_legend(self):
        survey = SimpleItem()
        alsoProvides(survey, ISurvey)
        survey.tool_type = "inventory"
        legend = self.legend(survey)
        self.assertEqual(
            [
                (item["class"], str(item["title"]), item["title"].domain)
                for item in legend
            ],
            [
                ("unvisited", "Not yet answered", "euphorie"),
                ("answered", "Answered", "euphorie"),
            ],
        )

    def test_standard_legend(self):
        survey = SimpleItem()
        alsoProvides(survey, ISurvey)
        survey.tool_type = "classic"
        self.assertEqual(self.legend(survey), WebHelpers.navigation_tree_legend)
        self.assertEqual(self.legend(self.portal), WebHelpers.navigation_tree_legend)
