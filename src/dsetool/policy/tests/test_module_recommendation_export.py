from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.content.module import Module
from euphorie.content.survey import Survey
from euphorie.testing import EuphorieIntegrationTestCase
from lxml import etree
from osha.oira.interfaces import IOSHAContentSkinLayer
from plonetheme.nuplone.skin.interfaces import NuPloneSkin
from zope.component import getMultiAdapter
from zope.publisher.browser import TestRequest


class ModuleRecommendationExportTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING

    def test_module_recommendations(self):
        module = Module(title="Office", description="<p>Description</p>", optional=True)
        module.question = "Do you have an office?"
        module.recommendation = "<p>Lock the windows.</p>"
        child = Module(title="Garage", description="", optional=False)
        child.recommendation = ""
        module._setOb("1", child)
        for layer, name in (
            (NuPloneSkin, "export"),
            (IOSHAContentSkinLayer, "export"),
            (IOSHAContentSkinLayer, "quaive-export-survey"),
        ):
            view = getMultiAdapter((Survey(), TestRequest(skin=layer)), name=name)
            for translate in (False, True):
                for description in (False, True):
                    with self.subTest(
                        view=name,
                        layer=layer,
                        translate=translate,
                        description=description,
                    ):
                        view.is_etranslate_compatible = translate
                        view.include_module_description_texts = description
                        root = view.exportModule(etree.Element("root"), module)
                        tags = ["title"]
                        if description:
                            tags.append("description")
                        self.assertEqual(
                            [field.tag for field in root],
                            tags + ["recommendation", "question", "module"],
                        )
                        if translate:
                            self.assertEqual(
                                root.findtext("recommendation/p"), "Lock the windows."
                            )
                        else:
                            self.assertEqual(
                                root.findtext("recommendation"), module.recommendation
                            )
                        self.assertIsNone(root.find("module/recommendation"))
