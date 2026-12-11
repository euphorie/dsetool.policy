from euphorie.content.browser.export import ExportSurvey
from osha.oira.content.browser.export import OSHAExportSurvey
from osha.oira.ploneintranet.quaive_export import QuaiveExportSurvey


class ModuleRecommendationExportMixin:
    def exportModule(self, parent, module):
        node = super().exportModule(parent, module)
        recommendation = getattr(module, "recommendation", None)
        if recommendation:
            self._add_string_or_html(node, recommendation, "recommendation")
            # Keep the inventory XML field order: title, description, recommendation.
            index = 2 if node.find("description") is not None else 1
            node.insert(index, node[-1])
        return node


class InventoryExportSurvey(ModuleRecommendationExportMixin, ExportSurvey):
    """NuPlone inventory export."""


class InventoryOSHAExportSurvey(ModuleRecommendationExportMixin, OSHAExportSurvey):
    """OSHA inventory export."""


class InventoryQuaiveExportSurvey(ModuleRecommendationExportMixin, QuaiveExportSurvey):
    """Quaive inventory export."""
