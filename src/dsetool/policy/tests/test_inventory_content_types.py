from dsetool.policy.content.choice import Choice
from dsetool.policy.content.choice import IChoice
from dsetool.policy.content.option import IOption
from dsetool.policy.content.recommendation import IRecommendation
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.content.tests.utils import addSurvey
from euphorie.content.tests.utils import createSector
from euphorie.testing import EuphorieIntegrationTestCase
from lxml import etree
from osha.oira.interfaces import IOSHAContentSkinLayer
from plone import api
from plone.dexterity.utils import createContentInContainer
from zope.component import getMultiAdapter

import pickle


class InventoryContentTypeTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING
    request_layer = IOSHAContentSkinLayer

    def test_legacy_pickle_globals(self):
        for name, obj in (
            ("choice", Choice),
            ("choice", IChoice),
            ("option", IOption),
            ("recommendation", IRecommendation),
        ):
            with self.subTest(obj=obj):
                reference = f"ceuphorie.content.{name}\n{obj.__name__}\n.".encode()
                self.assertIs(pickle.loads(reference), obj)

    def test_existing_site_upgrade(self):
        self.loginAsPortalOwner()
        types = self.portal.portal_types
        survey = addSurvey(createSector(self.portal, login="sector"))
        survey.tool_type = "inventory"
        module = createContentInContainer(survey, "euphorie.module", title="Module")
        for name in ("choice", "option", "recommendation"):
            fti = types[f"euphorie.{name}"]
            fti._updateProperty("schema", f"euphorie.content.{name}.I{name.title()}")
        fti = types["euphorie.choice"]
        fti._updateProperty("klass", "euphorie.content.choice.Choice")
        fti.title = "Local choice title"

        choice = createContentInContainer(module, "euphorie.choice", title="Choice")
        option = createContentInContainer(choice, "euphorie.option", title="Option")
        recommendation = createContentInContainer(
            option, "euphorie.recommendation", title="Recommendation", text="Use gloves"
        )
        dependent = createContentInContainer(module, "euphorie.choice", title="Follow-up")
        api.relation.create(source=dependent, target=option, relationship="condition")
        types.manage_delObjects(["euphorie.option"])
        setup = self.portal.portal_setup
        steps = setup.listUpgrades("dsetool.policy:default", show_old=True, simple=True)
        step = next(step for step in steps if step.dest == ("20261211000004",))
        step.doStep(setup)
        step.doStep(setup)

        self.assertEqual(fti.klass, "dsetool.policy.content.choice.Choice")
        self.assertEqual(fti.title, "Local choice title")
        self.assertEqual(recommendation.text, "Use gloves")
        self.assertEqual(
            dependent.get_client_condition(), "/".join(option.getPhysicalPath()[-3:])
        )
        for obj, schema in (
            (choice, IChoice),
            (option, IOption),
            (recommendation, IRecommendation),
        ):
            with self.subTest(portal_type=obj.portal_type):
                self.assertEqual(types[obj.portal_type].schema, schema.__identifier__)
                self.assertTrue(schema.providedBy(obj))
                brains = self.portal.portal_catalog(
                    UID=obj.UID(), object_provides=schema.__identifier__
                )
                self.assertEqual(len(brains), 1)
        self.assertIn(
            "euphorie.recommendation", types["euphorie.option"].allowed_content_types
        )
        export = getMultiAdapter((survey, self.get_client_request()), name="export")
        exported = export.exportModule(etree.Element("survey"), module)
        self.assertEqual(
            exported.findtext("choice/option/recommendation/text_html"), "Use gloves"
        )
