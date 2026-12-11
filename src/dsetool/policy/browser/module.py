from dsetool.policy.model import VISIBLE_QUESTION_FILTER
from osha.oira.client.browser.module import OSHAIdentificationView


class ModuleIdentificationView(OSHAIdentificationView):
    question_filter = VISIBLE_QUESTION_FILTER
