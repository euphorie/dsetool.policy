from Acquisition import aq_chain
from Acquisition import aq_inner
from euphorie.content.survey import ISurvey
from plone.app.vocabularies.catalog import StaticCatalogVocabulary


def ChoiceConditionsVocabulary(context=None):
    query = {
        "portal_type": ["euphorie.option"],
        "sort_on": "path",
    }
    if context is not None:
        for parent in aq_chain(aq_inner(context)):
            if ISurvey.providedBy(parent):
                query["path"] = "/".join(parent.getPhysicalPath())
    return StaticCatalogVocabulary(query)
