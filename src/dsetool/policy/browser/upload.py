from copy import deepcopy
from euphorie.content.browser import upload
from euphorie.content.browser.upload import attr_bool
from euphorie.content.browser.upload import attr_unicode
from euphorie.content.browser.upload import el_unicode
from euphorie.content.browser.upload import XMLNS
from osha.oira.content.browser import export as osha_export
from osha.oira.ploneintranet import quaive_upload
from plone import api
from plone.dexterity.utils import createContentInContainer


class InventoryImportMixin:
    def __init__(self, context):
        super().__init__(context)
        self.options = {}
        self.conditions = []

    def ImportSurvey(self, node, group, version_title):
        self.options.clear()
        self.conditions.clear()
        survey = super().ImportSurvey(node, group, version_title)
        for choice, condition in self.conditions:
            for option_id in condition.split("|"):
                if option_id in self.options:
                    api.relation.create(
                        source=choice,
                        target=self.options[option_id],
                        relationship="condition",
                    )
        return survey

    def ImportModule(self, node, parent):
        module = self._import_container(super().ImportModule, node, parent)
        module.recommendation = el_unicode(
            node,
            "recommendation",
            is_etranslate_compatible=self.is_etranslate_compatible,
        )
        return module

    def ImportProfileQuestion(self, node, parent):
        return self._import_container(super().ImportProfileQuestion, node, parent)

    def _import_container(self, import_container, node, parent):
        if node.find(XMLNS + "choice") is None:
            return import_container(node, parent)

        # Let the base importer handle the container fields, then create its
        # questions in XML order, including choices between risks and modules.
        importers = {
            XMLNS + "risk": self.ImportRisk,
            XMLNS + "module": self.ImportModule,
            XMLNS + "choice": self.ImportChoice,
        }
        fields = node.makeelement(node.tag, attrib=dict(node.attrib), nsmap=node.nsmap)
        for child in node.iterchildren():
            if child.tag not in importers:
                fields.append(deepcopy(child))
        container = import_container(fields, parent)
        for child in node.iterchildren():
            if child.tag in importers:
                importers[child.tag](child, container)
        return container

    def ImportRecommendation(self, node, option):
        """Import a recommendation under its option."""
        recommendation = createContentInContainer(
            option, "euphorie.recommendation", title=str(node.title)
        )
        recommendation.external_id = attr_unicode(node, "external-id")
        recommendation.description = el_unicode(
            node, "description", is_etranslate_compatible=self.is_etranslate_compatible
        )
        recommendation.text = el_unicode(node, "text_html")

    def ImportOption(self, node, choice):
        """Import an option and its recommendations under a choice."""
        option = createContentInContainer(
            choice, "euphorie.option", title=str(node.title)
        )
        option.external_id = attr_unicode(node, "external-id")
        option.description = el_unicode(
            node, "description", is_etranslate_compatible=self.is_etranslate_compatible
        )
        self.options[el_unicode(node, "condition-id")] = option
        for child in node.iterchildren(tag=XMLNS + "recommendation"):
            self.ImportRecommendation(child, option)

    def ImportChoice(self, node, module):
        """Import a choice and its options under a module or profile question."""
        choice = createContentInContainer(
            module, "euphorie.choice", title=str(node.title)
        )
        choice.external_id = attr_unicode(node, "external-id")
        choice.description = el_unicode(
            node, "description", is_etranslate_compatible=self.is_etranslate_compatible
        )
        choice.allow_multiple_options = attr_bool(
            node, "allow-multiple-options", "value"
        )
        condition = el_unicode(node, "condition")
        if condition:
            self.conditions.append((choice, condition))
        for child in node.iterchildren(tag=XMLNS + "option"):
            self.ImportOption(child, choice)


class InventorySurveyImporter(InventoryImportMixin, upload.SurveyImporter):
    """Import inventory surveys from XML."""


class InventorySectorImporter(InventoryImportMixin, upload.SectorImporter):
    """Import a sector and its inventory survey from XML."""


class InventoryOSHASurveyImporter(InventoryImportMixin, osha_export.SurveyImporter):
    """Import inventory surveys with the OSHA profile-question fields."""


class InventoryImportSurvey(upload.ImportSurvey):
    importer_factory = InventorySurveyImporter


class InventoryOSHAImportSurvey(osha_export.OSHAImportSurvey):
    importer_factory = InventoryOSHASurveyImporter


class InventoryQuaiveImportSurvey(quaive_upload.ImportSurvey):
    importer_factory = InventorySurveyImporter
