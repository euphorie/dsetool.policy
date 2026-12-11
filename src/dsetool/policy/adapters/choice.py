from Acquisition import aq_chain
from Acquisition import aq_inner
from euphorie.content.fti import ConditionalDexterityFTI
from euphorie.content.fti import IConstructionFilter
from euphorie.content.survey import ISurvey
from zope.component import adapter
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
                return parent.get_tool_type_info().get("allow_choice", False)
        # If we're not inside a survey we don't care what happens
        return True
