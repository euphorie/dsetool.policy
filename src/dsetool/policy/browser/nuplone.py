from dsetool.policy.content.choice import IChoice
from dsetool.policy.content.option import IOption
from euphorie.content.browser.module import ModuleView
from euphorie.content.browser.profilequestion import ProfileQuestionView
from euphorie.content.risk import IRisk
from euphorie.content.utils import DragDropHelper
from plone.dexterity.browser.view import DefaultView


class ChoiceView(DefaultView, DragDropHelper):
    @property
    def options(self):
        return [
            {
                "id": option.id,
                "url": option.absolute_url(),
                "title": option.title,
            }
            for option in self.context.values()
            if IOption.providedBy(option)
        ]


class InventoryQuestionsMixin:
    @property
    def risks(self):
        return [
            self._morph(child)
            for child in self.context.values()
            if IRisk.providedBy(child) or IChoice.providedBy(child)
        ]


class InventoryModuleView(InventoryQuestionsMixin, ModuleView):
    """Include choices in the module's question list."""


class InventoryProfileQuestionView(InventoryQuestionsMixin, ProfileQuestionView):
    """Include choices in the profile question's question list."""
