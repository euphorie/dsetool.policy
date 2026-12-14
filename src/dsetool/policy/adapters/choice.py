from Acquisition import aq_chain
from Acquisition import aq_inner
from dsetool.policy.content.choice import IChoice
from dsetool.policy.model import Choice
from euphorie.client.interfaces import ISurveyTreeItemFactory
from euphorie.content.fti import ConditionalDexterityFTI
from euphorie.content.fti import IConstructionFilter
from euphorie.content.survey import get_tool_type
from euphorie.content.survey import ISurvey
from euphorie.content.utils import IToolTypesInfo
from zope.component import adapter
from zope.component import getUtility
from zope.interface import implementer
from zope.interface import Interface


@adapter(ConditionalDexterityFTI, Interface)
@implementer(IConstructionFilter)
class ChoiceConstructionFilter:
    """FTI construction filter for choices. This filter makes sure
    that Choice objects can only be added to tools of a `tool_type` that supports them.

    This multi adapter requires the use of the conditional FTI as implemented
    by :py:class:`euphorie.content.fti.ConditionalDexterityFTI`.
    """

    def __init__(self, fti, container):
        self.fti = fti
        self.container = container

    def allowed(self):
        """A choice is allowed to be created if the `tool_type` supports it.

        :rtype: bool
        """
        for parent in aq_chain(aq_inner(self.container)):
            if ISurvey.providedBy(parent):
                info = getUtility(IToolTypesInfo)
                tool_types = info()
                tool_type = get_tool_type(parent)
                if tool_type not in tool_types:
                    tool_type = info.default_tool_type
                return tool_types[tool_type].get("allow_choice", False)
        # If we're not inside a survey we don't care what happens
        return True


@adapter(IChoice)
@implementer(ISurveyTreeItemFactory)
class ChoiceTreeItemFactory:
    def __init__(self, context):
        self.context = context

    def __call__(self, title):
        return Choice(
            title=title,
            postponed=False,
            condition=self.context.get_client_condition() or None,
        )
