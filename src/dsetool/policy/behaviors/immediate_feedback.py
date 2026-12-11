from euphorie import MessageFactory as _
from plone.autoform.interfaces import IFormFieldProvider
from plone.supermodel import model
from plonetheme.nuplone.z3cform.directives import depends
from zope import schema
from zope.interface import provider


@provider(IFormFieldProvider)
class IImmediateFeedback(model.Schema):
    depends("IImmediateFeedback.show_immediate_feedback", "tool_type", "==", "inventory")
    show_immediate_feedback = schema.Bool(
        title=_(
            "label_show_immediate_feedback",
            default="Show recommendations as immediate feedback",
        ),
        description=_(
            "description_show_immediate_feedback",
            default="After the user has selected an option for a choice, show any "
            "associated recommendations before proceeding to the next choice",
        ),
        required=False,
        default=False,
    )
