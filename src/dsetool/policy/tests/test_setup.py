"""Setup tests for this package."""

from dsetool.policy import testing
from euphorie.content.utils import IToolTypesInfo
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.base.utils import get_installer
from zope.component import getMultiAdapter
from zope.component import getUtility
from zope.publisher.interfaces import IPublishTraverse

import json
import unittest


NAVIGATION_TILE = "plonetheme.nuplone.appconfigtile_navigation"


class TestSetup(unittest.TestCase):
    """Test that dsetool.policy is properly installed."""

    layer = testing.DSETOOL_POLICY_INTEGRATION_TESTING

    def setUp(self):
        """Custom shared utility setup for tests."""
        self.portal = self.layer["portal"]
        self.installer = get_installer(self.portal, self.layer["request"])

    def test_product_installed(self):
        """Test if dsetool.policy is installed."""
        self.assertTrue(self.installer.is_product_installed("dsetool.policy"))

    def test_browserlayer(self):
        """Test that IDSEToolPolicyLayer is registered."""
        from dsetool.policy import interfaces
        from plone.browserlayer import utils

        self.assertIn(interfaces.IDSEToolPolicyLayer, utils.registered_layers())

    def test_jbot(self):
        """Test that z3c.jbot is installed."""
        request = self.layer["request"]

        traverser = getMultiAdapter((self.portal.client, request), IPublishTraverse)
        login_view = traverser.publishTraverse(request, "login")
        self.assertEqual(
            login_view.index.filename.endswith(
                "dsetool/policy/browser/overrides/euphorie.client.browser.templates.login.pt"  # noqa: E501
            ),
            True,
        )

    def test_inventory_tool_type(self):
        info = getUtility(IToolTypesInfo)
        self.assertEqual(list(info()), ["classic", "existing_measures", "inventory"])
        self.assertEqual(info.default_tool_type, "classic")
        self.assertTrue(info()["inventory"]["allow_choice"])

    def test_inventory_tool_type_upgrade(self):
        self.portal.getSiteManager().unregisterUtility(provided=IToolTypesInfo)
        self.assertNotIn("inventory", getUtility(IToolTypesInfo)())

        setup = self.portal.portal_setup
        steps = setup.listUpgrades("dsetool.policy:default", show_old=True, simple=True)
        step = next(step for step in steps if step.dest == ("20261211000000",))
        step.doStep(setup)
        self.assertTrue(getUtility(IToolTypesInfo)()["inventory"]["allow_choice"])

    def test_workflows_assignments(self):
        workflow = api.portal.get_tool("portal_workflow")
        self.assertEqual(workflow.getChainFor("euphorie.choice"), ())
        self.assertEqual(workflow.getChainFor("euphorie.option"), ())
        self.assertEqual(
            workflow.getChainFor("euphorie.recommendation"),
            ("dsetool_recommendation_workflow",),
        )

    def test_inventory_navigation_tile(self):
        tiles = json.loads(api.portal.get_registry_record(NAVIGATION_TILE))["tiles"]
        self.assertIn("'euphorie.choice'", tiles)
        self.assertIn("'euphorie.option'", tiles)

    def test_navigation_tile_upgrade_preserves_customizations(self):
        config = {
            "type": "group",
            "tiles": (
                "navtree [context.portal_type in "
                "['custom', 'euphorie.choice'] ]\nlocal.tile"
            ),
        }
        api.portal.set_registry_record(NAVIGATION_TILE, json.dumps(config))
        setup = self.portal.portal_setup
        steps = setup.listUpgrades("dsetool.policy:default", show_old=True, simple=True)
        step = next(s for s in steps if s.dest == ("20261214000000",))
        step.doStep(setup)
        step.doStep(setup)
        config["tiles"] = config["tiles"].replace(
            "'euphorie.choice'", "'euphorie.choice', 'euphorie.option'"
        )
        self.assertEqual(
            json.loads(api.portal.get_registry_record(NAVIGATION_TILE)), config
        )

    def test_plone_displayed_types(self):
        """Check that the custom dsetool types are in the Plone displayed types list."""
        dsetool_types = (
            "euphorie.choice",
            "euphorie.recommendation",
            "euphorie.option",
        )
        displayed_types = api.portal.get_registry_record(
            "plone.displayed_types", default=()
        )
        for type in dsetool_types:
            self.assertIn(type, displayed_types, f"{type!r} not in displayed types")


class TestUninstall(unittest.TestCase):
    layer = testing.DSETOOL_POLICY_INTEGRATION_TESTING

    def setUp(self):
        self.portal = self.layer["portal"]
        self.installer = get_installer(self.portal, self.layer["request"])
        roles_before = api.user.get_roles(TEST_USER_ID)
        setRoles(self.portal, TEST_USER_ID, ["Manager"])
        self.installer.uninstall_product("dsetool.policy")
        setRoles(self.portal, TEST_USER_ID, roles_before)

    def test_inventory_types_removed(self):
        for name in ("choice", "option", "recommendation"):
            self.assertNotIn(f"euphorie.{name}", self.portal.portal_types.objectIds())

    def test_module_choice_type_removed(self):
        allowed = self.portal.portal_types["euphorie.module"].allowed_content_types
        self.assertNotIn("euphorie.choice", allowed)
        self.assertIn("euphorie.risk", allowed)
        self.assertIn("euphorie.module", allowed)

    def test_module_recommendation_behavior_removed(self):
        behaviors = self.portal.portal_types["euphorie.module"].behaviors
        self.assertNotIn("dsetool.module_recommendation", behaviors)
        self.assertTrue(behaviors)

    def test_survey_feedback_behavior_removed(self):
        behaviors = self.portal.portal_types["euphorie.survey"].behaviors
        self.assertNotIn("dsetool.immediate_feedback", behaviors)
        self.assertIn("osha.oira.content.survey.IOSHASurvey", behaviors)

    def test_inventory_tool_type_removed(self):
        self.assertNotIn("inventory", getUtility(IToolTypesInfo)())

    def test_product_uninstalled(self):
        """Test if dsetool.policy is cleanly uninstalled."""
        self.assertFalse(self.installer.is_product_installed("dsetool.policy"))

    def test_browserlayer_removed(self):
        """Test that ICollectiveHardeningLayer is removed."""
        from dsetool.policy import interfaces
        from plone.browserlayer import utils

        self.assertNotIn(interfaces.IDSEToolPolicyLayer, utils.registered_layers())

    def test_plone_displayed_types(self):
        """Check that the custom dsetool types are not
        in the Plone displayed types list anymore after the product is uninstalled
        """
        dsetool_types = (
            "euphorie.choice",
            "euphorie.recommendation",
            "euphorie.option",
        )
        displayed_types = api.portal.get_registry_record(
            "plone.displayed_types", default=()
        )
        for type in dsetool_types:
            self.assertNotIn(
                type, displayed_types, f"{type!r} still in displayed types"
            )

    def test_inventory_navigation_tile_removed(self):
        tiles = json.loads(api.portal.get_registry_record(NAVIGATION_TILE))["tiles"]
        self.assertIn("'euphorie.module'", tiles)
        self.assertNotIn("'euphorie.choice'", tiles)
        self.assertNotIn("'euphorie.option'", tiles)
