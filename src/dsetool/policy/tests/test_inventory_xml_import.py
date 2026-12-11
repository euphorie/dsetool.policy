from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.content.browser.upload import NSMAP
from euphorie.content.tests.utils import createSector
from euphorie.testing import EuphorieIntegrationTestCase
from lxml import etree
from osha.oira.interfaces import IOSHAContentSkinLayer
from plone import api
from plone.dexterity.utils import createContentInContainer
from plonetheme.nuplone.skin.interfaces import NuPloneSkin
from zope.component import getMultiAdapter
from zope.publisher.browser import TestRequest


class InventoryXMLImportTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING

    def test_round_trip(self):
        self.loginAsPortalOwner()
        sector = createSector(self.portal, login="sector")
        group = createContentInContainer(sector, "euphorie.surveygroup", title="Group")
        survey = createContentInContainer(
            group, "euphorie.survey", title="Inventory", tool_type="inventory"
        )
        profile = createContentInContainer(
            survey, "euphorie.profilequestion", title="Profile", question="Where?"
        )
        dependent = createContentInContainer(
            profile, "euphorie.choice", title="Follow-up"
        )
        module = createContentInContainer(profile, "euphorie.module", title="Module")
        module.recommendation = "<p>Use gloves</p>"
        source = createContentInContainer(
            module, "euphorie.choice", title="Equipment", allow_multiple_options=True
        )
        source.external_id = "choice-1"
        dependent.allow_multiple_options = False
        for title in ("Desk", "Chair"):
            option = createContentInContainer(source, "euphorie.option", title=title)
            option.external_id = title
            api.relation.create(
                source=dependent, target=option, relationship="condition"
            )
        rec = createContentInContainer(
            option, "euphorie.recommendation", title="Height", text="<p>Adjust it</p>"
        )
        rec.description = "<p>Details</p>"
        rec.external_id = "rec-1"
        for layer, export_name, upload_name in (
            (NuPloneSkin, "export", "upload"),
            (IOSHAContentSkinLayer, "export", "upload"),
            (IOSHAContentSkinLayer, "quaive-export-survey", "quaive-upload-survey"),
        ):
            request = TestRequest(skin=layer)
            export = getMultiAdapter((survey, request), name=export_name)
            upload = getMultiAdapter((sector, request), name=upload_name)
            importer = upload.importer_factory(sector)
            for translate in (False, True):
                with self.subTest(layer=layer, view=upload_name, translate=translate):
                    root = etree.Element("sector", nsmap=NSMAP)
                    export.is_etranslate_compatible = translate
                    export.exportSurvey(root, survey)
                    imported = importer(etree.tostring(root), "Copy", "Copy", translate)
                    (new_profile,) = imported.values()
                    new_dependent, new_module = new_profile.values()
                    (new_source,) = new_module.values()
                    new_options = list(new_source.values())
                    self.assertEqual(new_source.external_id, "choice-1")
                    self.assertTrue(new_source.allow_multiple_options)
                    self.assertFalse(new_dependent.allow_multiple_options)
                    self.assertEqual(
                        [o.external_id for o in new_options], ["Desk", "Chair"]
                    )
                    self.assertEqual(
                        [r.to_object.UID() for r in new_dependent.condition],
                        [o.UID() for o in new_options],
                    )
                    self.assertNotEqual(new_options[-1].UID(), option.UID())
                    self.assertEqual(
                        new_module.recommendation.strip(), module.recommendation
                    )
                    (new_rec,) = new_options[-1].values()
                    self.assertEqual(new_rec.description.strip(), rec.description)
                    self.assertEqual(new_rec.text, rec.text)
                    self.assertEqual(new_rec.external_id, rec.external_id)

    def test_profile_question_upgrade(self):
        fti = self.portal.portal_types["euphorie.profilequestion"]
        previous = tuple(t for t in fti.allowed_content_types if t != "euphorie.choice")
        fti.allowed_content_types = previous
        setup = self.portal.portal_setup
        steps = setup.listUpgrades("dsetool.policy:default", show_old=True, simple=True)
        step = next(s for s in steps if s.dest == ("20261211000006",))
        step.doStep(setup)
        self.assertEqual(fti.allowed_content_types, (*previous, "euphorie.choice"))
