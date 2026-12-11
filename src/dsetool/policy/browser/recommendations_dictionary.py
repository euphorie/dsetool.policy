from dsetool.policy import utils
from dsetool.policy.browser.report import InventoryReportBase
from euphorie.client.browser.pdf import PdfView
from plone import api
from plone.memoize.view import memoize
from urllib.parse import quote


class RecommendationsDictionary(InventoryReportBase):
    """Display all recommendations for all modules in a survey."""

    image_directory = "dictionary_images"

    @property
    @memoize
    def country_code(self):
        return self.context.aq_parent.aq_parent.id

    @property
    def survey(self):
        return self.context


class RecommendationsDictionaryPDF(PdfView):
    """Re-use the parts from the @@pdf view to generate a PDF file from a view."""

    def __call__(self):
        context = self.context
        request = self.request
        utils.set_language(context, request)
        view = api.content.get_view("recommendations-dictionary", context, request)
        pdf = self.view_to_pdf(view)
        filename = f"Recommentations Dictionary - {context.title}.pdf"

        context.REQUEST.RESPONSE.setHeader("Content-Type", "application/pdf")
        context.REQUEST.RESPONSE.setHeader(
            "Content-Disposition", "attachment;filename*=UTF-8''%s" % quote(filename)
        )
        return pdf
