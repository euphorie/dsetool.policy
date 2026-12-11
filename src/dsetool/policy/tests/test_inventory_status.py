from dsetool.policy.browser.status import StatusInventory
from dsetool.policy.interfaces import IDSEToolPolicyClientLayer
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from dsetool.policy.tests.test_navigation_view import createSurvey
from dsetool.policy.tests.test_navigation_view import TraversedSession
from euphorie.client import model
from euphorie.client.browser import session
from euphorie.testing import EuphorieIntegrationTestCase
from OFS.SimpleItem import SimpleItem
from types import SimpleNamespace
from unittest.mock import patch
from zope.component import getMultiAdapter


class InventoryStatusTests(EuphorieIntegrationTestCase):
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

    def test_inventory_status(self):
        module = self.session.addChild(
            model.Module(title="Module", module_id="1", zodb_path="1")
        )
        selected = module.addChild(model.Choice(title="Selected", zodb_path="1/1"))
        selected.set_options_by_zodb_path(["1/1/yes"])
        module.addChild(
            model.Choice(title="Postponed", postponed=True, zodb_path="1/2")
        )
        module.addChild(model.Choice(title="Unvisited", zodb_path="1/3"))
        module.addChild(
            model.Choice(title="Conditional", condition="1/1/yes", zodb_path="1/4")
        )
        model.Session.flush()

        view = self.view("status_inventory")
        self.assertIsInstance(view, StatusInventory)
        self.assertEqual(view.get_inventory_status(), [(module, 2, 1)])
        self.assertEqual(
            view.get_module_url(module), "http://nohost/survey/1/@@identification"
        )

    def test_inventory_redirects(self):
        for name in ("status", "status_info", "risks_overview", "measures_overview"):
            with self.subTest(name=name):
                view = self.view(name)
                with patch.object(
                    type(view.webhelpers), "redirectOnSurveyUpdate", return_value=False
                ):
                    view()
                self.assertEqual(
                    view.request.response.getHeader("Location"),
                    "http://nohost/survey/@@status_inventory",
                )

    def test_classic_status_uses_upstream_templates(self):
        self.survey.tool_type = "classic"
        for name, package in (
            ("status", "osha/oira"),
            ("status_info", "euphorie"),
            ("risks_overview", "euphorie"),
            ("measures_overview", "euphorie"),
        ):
            with self.subTest(name=name):
                view = self.view(name)
                self.assertTrue(
                    view.index.filename.endswith(
                        f"{package}/client/browser/templates/{name}.pt"
                    )
                )
                with patch.object(session.Status, "__call__", return_value="classic"):
                    self.assertEqual(view(), "classic")

    def test_survey_update_takes_precedence(self):
        for name in ("status", "status_inventory"):
            with self.subTest(name=name):
                view = self.view(name)

                def redirect_to_update():
                    view.request.response.redirect("http://nohost/survey/@@update")
                    return True

                with patch.object(
                    type(view.webhelpers),
                    "redirectOnSurveyUpdate",
                    side_effect=redirect_to_update,
                ):
                    view()
                self.assertEqual(
                    view.request.response.getHeader("Location"),
                    "http://nohost/survey/@@update",
                )

    def test_inventory_status_requires_session_access(self):
        view = self.view("status_inventory")
        helpers = SimpleNamespace(
            _survey=SimpleNamespace(language="en"),
            can_view_session=False,
            client_url="http://nohost/client",
            redirectOnSurveyUpdate=lambda: False,
        )
        with patch.object(StatusInventory, "webhelpers", helpers):
            view()
        self.assertEqual(
            view.request.response.getHeader("Location"), "http://nohost/client"
        )
