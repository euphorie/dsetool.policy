from dsetool.policy.model import VISIBLE_QUESTION_FILTER
from euphorie.client.browser.risk import IdentificationView
from plone import api
from Products.Five.browser.pagetemplatefile import ViewPageTemplateFile


class RiskIdentificationView(IdentificationView):
    question_filter = VISIBLE_QUESTION_FILTER
    default_template = ViewPageTemplateFile("templates/risk_identification.pt")

    def proceed_to_next(self, reply):
        navigation = api.content.get_view("navigation", self.context, self.request)
        return navigation.proceed_to_next(reply)
