from dsetool.policy.content.choice import IChoice
from dsetool.policy.content.option import IOption
from dsetool.policy.content.recommendation import IRecommendation
from euphorie.content.browser.export import ExportSurvey
from euphorie.content.module import IModule
from euphorie.content.risk import IRisk
from lxml import etree
from osha.oira.content.browser.export import OSHAExportSurvey
from osha.oira.ploneintranet.quaive_export import QuaiveExportSurvey


class InventoryExportMixin:
    def exportModule(self, parent, module):
        node = super().exportModule(parent, module)
        recommendation = getattr(module, "recommendation", None)
        if recommendation:
            self._add_string_or_html(node, recommendation, "recommendation")
            # Keep the inventory XML field order: title, description, recommendation.
            index = 2 if node.find("description") is not None else 1
            node.insert(index, node[-1])
        first_question = next(node.iterchildren("module", "risk"), None)
        index = node.index(first_question) if first_question is not None else len(node)
        self._insert_choices(node, module, index)
        return node

    def exportProfileQuestion(self, parent, profile):
        node = super().exportProfileQuestion(parent, profile)
        # OSHA appends extra profile fields after the exported questions.
        index = node.index(node.find("use-location-question")) + 1
        self._insert_choices(node, profile, index)
        return node

    def _insert_choices(self, node, container, index):
        """Interleave choices with the modules and risks exported by Euphorie."""
        for child in container.values():
            if IChoice.providedBy(child):
                node.insert(index, self.exportChoice(node, child))
            elif not (IModule.providedBy(child) or IRisk.providedBy(child)):
                continue
            index += 1

    def _inventory_node(self, parent, tag, item):
        node = etree.SubElement(parent, tag)
        if getattr(item, "external_id", None):
            node.set("external-id", item.external_id)
        etree.SubElement(node, "title").text = item.title
        self._add_string_or_html(node, item.description, "description")
        return node

    def exportChoice(self, parent, choice):
        node = self._inventory_node(parent, "choice", choice)
        etree.SubElement(
            node,
            "allow-multiple-options",
            value="true" if choice.allow_multiple_options else "false",
        )
        etree.SubElement(node, "condition").text = choice.get_client_condition()
        for option in choice.values():
            if IOption.providedBy(option):
                self.exportOption(node, option)
        return node

    def exportOption(self, parent, option):
        node = self._inventory_node(parent, "option", option)
        etree.SubElement(node, "condition-id").text = "/".join(
            option.getPhysicalPath()[-3:]
        )
        for recommendation in option.values():
            if IRecommendation.providedBy(recommendation):
                self.exportRecommendation(node, recommendation)
        return node

    def exportRecommendation(self, parent, recommendation):
        node = self._inventory_node(parent, "recommendation", recommendation)
        etree.SubElement(node, "text_html").text = recommendation.text
        return node


class InventoryExportSurvey(InventoryExportMixin, ExportSurvey):
    """NuPlone inventory export."""


class InventoryOSHAExportSurvey(InventoryExportMixin, OSHAExportSurvey):
    """OSHA inventory export."""


class InventoryQuaiveExportSurvey(InventoryExportMixin, QuaiveExportSurvey):
    """Quaive inventory export."""
