from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.content.tests.utils import addSurvey
from euphorie.content.tests.utils import createSector
from euphorie.testing import EuphorieIntegrationTestCase
from lxml import etree
from osha.oira.interfaces import IOSHAContentSkinLayer
from plone import api
from plone.dexterity.utils import createContentInContainer
from plonetheme.nuplone.skin.interfaces import NuPloneSkin
from zope.component import getMultiAdapter
from zope.publisher.browser import TestRequest


class InventoryChoiceExportTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING

    def test_order_and_condition_references(self):
        self.loginAsPortalOwner()
        survey = addSurvey(createSector(self.portal, login="sector"))
        survey.tool_type = "inventory"
        profile = createContentInContainer(
            survey, "euphorie.profilequestion", title="Profile"
        )
        # Profile questions can contain choices in existing and imported surveys.
        first = createContentInContainer(
            profile, "euphorie.choice", title="First", checkConstraints=False
        )
        module = createContentInContainer(profile, "euphorie.module", title="Module")
        second = createContentInContainer(module, "euphorie.choice", title="Second")
        createContentInContainer(
            module, "euphorie.risk", title="Risk", checkConstraints=False
        )
        last = createContentInContainer(module, "euphorie.choice", title="Last")
        createContentInContainer(
            profile, "euphorie.choice", title="Final", checkConstraints=False
        )
        first.external_id = "choice-1"
        first.allow_multiple_options = True
        last.allow_multiple_options = False
        option = createContentInContainer(first, "euphorie.option", title="Yes")
        option.external_id = "option-1"
        rec = createContentInContainer(
            option, "euphorie.recommendation", title="Advice"
        )
        rec.external_id = "rec-1"
        rec.description = "<p>Details</p>"
        rec.text = "<p>Use gloves</p>"
        api.relation.create(source=second, target=option, relationship="condition")

        for layer, name in (
            (NuPloneSkin, "export"),
            (IOSHAContentSkinLayer, "export"),
            (IOSHAContentSkinLayer, "quaive-export-survey"),
        ):
            view = getMultiAdapter((survey, TestRequest(skin=layer)), name=name)
            for translate in (False, True):
                with self.subTest(view=name, layer=layer, translate=translate):
                    view.is_etranslate_compatible = translate
                    root = view.exportProfileQuestion(etree.Element("survey"), profile)
                    self.assertEqual(
                        root.xpath("./choice/title/text() | ./module/title/text()"),
                        ["First", "Module", "Final"],
                    )
                    self.assertEqual(
                        root.xpath("./module/*/title/text()"),
                        ["Second", "Risk", "Last"],
                    )
                    first_xml = root.find("choice")
                    self.assertEqual(first_xml.get("external-id"), "choice-1")
                    self.assertEqual(
                        first_xml.find("option").get("external-id"), "option-1"
                    )
                    self.assertEqual(
                        first_xml.find("allow-multiple-options").get("value"), "true"
                    )
                    self.assertEqual(
                        root.find("module/choice[last()]/allow-multiple-options").get(
                            "value"
                        ),
                        "false",
                    )
                    reference = "/".join(option.getPhysicalPath()[-3:])
                    self.assertEqual(
                        first_xml.findtext("option/condition-id"), reference
                    )
                    self.assertEqual(
                        root.findtext("module/choice/condition"), reference
                    )
                    recommendation = first_xml.find("option/recommendation")
                    self.assertEqual(recommendation.get("external-id"), "rec-1")
                    self.assertEqual(recommendation.findtext("text_html"), rec.text)
                    if translate:
                        self.assertEqual(
                            recommendation.findtext("description/p"), "Details"
                        )
                    else:
                        self.assertEqual(
                            recommendation.findtext("description"), rec.description
                        )
