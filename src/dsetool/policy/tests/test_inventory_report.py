from dsetool.policy.browser.report import Report
from dsetool.policy.browser.report import ReportInventory
from dsetool.policy.interfaces import IDSEToolPolicyClientLayer
from dsetool.policy.model import Choice
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from dsetool.policy.tests.test_navigation_view import createSurvey
from dsetool.policy.tests.test_navigation_view import TraversedSession
from euphorie.client import model
from euphorie.client.browser.session import Report as EuphorieReport
from euphorie.testing import EuphorieIntegrationTestCase
from OFS.SimpleItem import SimpleItem
from types import SimpleNamespace
from unittest import mock
from unittest import TestCase
from zope.component import getMultiAdapter


class InventoryReportTests(TestCase):
    def setUp(self):
        def make_mock(id_, children=()):
            mymock = mock.Mock()
            mymock.id = id_
            for child in children:
                child.aq_parent = mymock
            mymock.objectIds = mock.Mock(return_value=[child.id for child in children])
            mymock.values = mock.Mock(return_value=children)
            return mymock

        choice00 = make_mock(
            "163",
            children=[make_mock("164", children=[make_mock("166")]), make_mock("165")],
        )
        choice01 = make_mock(
            "2", children=[make_mock("3", children=[make_mock("4")]), make_mock("5")]
        )
        choice02 = make_mock(
            "6",
            children=[
                make_mock("7", children=[make_mock("8")]),
                make_mock("11", children=[make_mock("12")]),
                make_mock("13", children=[make_mock("14")]),
            ],
        )

        module0 = make_mock("1", children=[choice00, choice01, choice02])

        mock_survey = make_mock("dsetool", children=[module0])

        self.mock_session = mock.Mock()
        self.mock_session.aq_parent = mock_survey

    @mock.patch.object(
        ReportInventory,
        "selected_paths",
        new=["1/163/164", "1/2/3", "1/6/7", "1/6/11", "1/6/13"],
    )
    def test_all_recommendations(self):
        view = ReportInventory(self.mock_session, None)
        modules = view.modules()
        options1 = list(view.get_selected_options(modules[0]))
        self.assertEqual(len(options1), 5)
        self.assertEqual(options1[0].aq_parent.id, "163")
        self.assertEqual(options1[0].id, "164")
        self.assertEqual(options1[1].aq_parent.id, "2")
        self.assertEqual(options1[1].id, "3")
        self.assertEqual(options1[2].aq_parent.id, "6")
        self.assertEqual(options1[2].id, "7")
        self.assertEqual(options1[3].aq_parent.id, "6")
        self.assertEqual(options1[3].id, "11")
        self.assertEqual(options1[4].aq_parent.id, "6")
        self.assertEqual(options1[4].id, "13")

    @mock.patch.object(
        ReportInventory,
        "selected_paths",
        new=["1/163/164", "1/2/5", "1/6/7", "1/6/11"],
    )
    def test_some_recommendations(self):
        view = ReportInventory(self.mock_session, None)
        modules = view.modules()
        options1 = list(view.get_selected_options(modules[0]))
        self.assertEqual(len(options1), 3)
        self.assertEqual(options1[0].aq_parent.id, "163")
        self.assertEqual(options1[0].id, "164")
        self.assertEqual(options1[1].aq_parent.id, "6")
        self.assertEqual(options1[1].id, "7")
        self.assertEqual(options1[2].aq_parent.id, "6")
        self.assertEqual(options1[2].id, "11")

    @mock.patch.object(
        ReportInventory,
        "selected_paths",
        new=["1/163/165", "1/2/5"],
    )
    def test_no_recommendations(self):
        view = ReportInventory(self.mock_session, None)
        modules = view.modules()
        options1 = list(view.get_selected_options(modules[0]))
        self.assertEqual(len(options1), 0)


class InventoryReportViewTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING
    request_layer = IDSEToolPolicyClientLayer

    def setUp(self):
        super().setUp()
        self.survey = SimpleItem()
        self.survey.tool_type = "inventory"
        self.session = createSurvey()
        self.context = TraversedSession(self.session).__of__(self.survey)

    def view(self, name):
        return getMultiAdapter((self.context, self.get_client_request()), name=name)

    def test_inventory_entry_point(self):
        view = self.view("report")
        helpers = SimpleNamespace(
            can_view_session=True, redirectOnSurveyUpdate=lambda: False
        )
        with mock.patch.object(Report, "webhelpers", helpers):
            view()
        self.assertEqual(
            view.request.response.getHeader("Location"),
            "http://nohost/survey/@@report_inventory",
        )

    def test_classic_entry_point(self):
        self.survey.tool_type = "classic"
        view = self.view("report")
        with mock.patch.object(EuphorieReport, "__call__", return_value="classic"):
            self.assertEqual(view(), "classic")

    def test_session_selection_in_both_formats(self):
        other = model.SurveySession(
            title="Other", zodb_path="other", account=self.session.account
        )
        model.Session.add(other)
        for survey, answer in ((self.session, "yes"), (other, "no")):
            choice = survey.addChild(Choice(title="Choice", zodb_path="1/2"))
            choice.set_options_by_zodb_path([f"1/2/{answer}"])
        model.Session.flush()
        for name in ("report_inventory", "report_inventory_pdf"):
            with self.subTest(name=name):
                view = self.view(name)
                self.assertIsInstance(view, ReportInventory)
                self.assertEqual(view.selected_paths, ["1/2/yes"])
                self.assertTrue(view.index.filename.endswith(f"templates/{name}.pt"))
