from dsetool.policy.interfaces import IDSEToolPolicyClientLayer
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.testing import EuphorieIntegrationTestCase
from lxml import etree
from lxml import html
from zope.component import getMultiAdapter

import json


class ClientResourceTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING
    request_layer = IDSEToolPolicyClientLayer

    def test_client_stylesheet_and_images(self):
        client = self.portal.client
        request = self.get_client_request(client=client)
        helpers = getMultiAdapter((client, request), name="webhelpers")
        fragment = html.fragment_fromstring(helpers.custom_css, create_parent=True)
        links = fragment.xpath("link[@rel='stylesheet']/@href")
        directory = "++resource++dsetool.resources/style"
        self.assertEqual(links, [f"{client.absolute_url()}/{directory}/all.css"])
        stylesheet = client.restrictedTraverse(f"{directory}/all.css").GET()
        for filename in (
            "EN_OSHA_Logo_Small Scale_RGB.svg",
            "portal-curve.svg",
            "EUOSHA_small_Negative.svg",
        ):
            with self.subTest(filename=filename):
                self.assertIn(f'url("{filename}")'.encode(), stylesheet)
                image = client.restrictedTraverse(f"{directory}/{filename}").GET()
                self.assertEqual(
                    etree.fromstring(image).tag, "{http://www.w3.org/2000/svg}svg"
                )

    def test_client_glossary_and_languages(self):
        client = self.portal.client
        request = self.get_client_request(client=client)
        helpers = getMultiAdapter((client, request), name="webhelpers")
        script = html.fragment_fromstring(helpers.custom_js)
        directory = "++resource++dsetool.resources/javascript"
        path = f"{directory}/glossary.js"
        self.assertEqual(script.get("src"), f"{client.absolute_url()}/{path}")
        self.assertTrue(client.restrictedTraverse(path).GET())

        languages = "AT_de de en es et is lt no pt ro sl".split()
        for language in languages:
            with self.subTest(language=language):
                path = f"{directory}/json/glossary_{language}.json"
                terms = json.loads(client.restrictedTraverse(path).GET())
                self.assertIsInstance(terms, dict)
