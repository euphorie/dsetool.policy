from euphorie import MessageFactory as _
from euphorie.htmllaundry.z3cform import HtmlText
from plone.autoform import directives
from plone.autoform.interfaces import IFormFieldProvider
from plone.supermodel import model
from plonetheme.nuplone.z3cform.widget import WysiwygFieldWidget
from zope.interface import provider


@provider(IFormFieldProvider)
class IModuleRecommendation(model.Schema):
    recommendation = HtmlText(
        title=_("label_module_recommendation", "Recommendation"),
        description=_(
            "help_module_recommendation",
            default="If this module is used as part of an inventory tool, this"
            "recommendation text will be used as in introduction in the report"
            "before individual recommendations are listed.",
        ),
        required=False,
    )
    directives.widget(recommendation=WysiwygFieldWidget)
    directives.order_after(recommendation="description")
