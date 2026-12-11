"""Setup tests for this package."""

from dsetool.policy import testing
from euphorie.content.utils import IToolTypesInfo
from Persistence.mapping import PersistentMapping
from plone import api
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.base.utils import get_installer
from Products.CMFPlone.WorkflowTool import WorkflowTool
from zope.component import getMultiAdapter
from zope.component import getUtility
from zope.publisher.interfaces import IPublishTraverse

import unittest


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
        """Check the workflow assignment for the custom dsetool types"""
        portal_types = [
            "euphorie.choice",
            "euphorie.recommendation",
            "euphorie.option",
        ]

        pw: WorkflowTool = api.portal.get_tool("portal_workflow")
        chains_by_type: PersistentMapping = pw._chains_by_type  # type: ignore

        for portal_type in portal_types:
            self.assertTupleEqual(
                chains_by_type[portal_type],
                (),
                f"Workflow chain for {portal_type} is not empty",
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
