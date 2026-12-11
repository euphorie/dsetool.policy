from dsetool.policy.interfaces import IDSEToolPolicyClientLayer
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.content.survey import ISurvey
from euphorie.testing import EuphorieIntegrationTestCase
from OFS.SimpleItem import SimpleItem
from zope.component import getMultiAdapter
from zope.interface import alsoProvides


class SurveyTitleTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING
    request_layer = IDSEToolPolicyClientLayer

    def test_title_inside_survey(self):
        survey = SimpleItem()
        alsoProvides(survey, ISurvey)
        survey.title = "Workplace inventory"
        child = SimpleItem().__of__(survey)
        view = getMultiAdapter((child, self.get_client_request()), name="webhelpers")
        self.assertEqual(view.get_survey_title, "Workplace inventory")

    def test_title_outside_survey(self):
        view = getMultiAdapter(
            (self.portal, self.get_client_request()), name="webhelpers"
        )
        self.assertIsNone(view.get_survey_title)
