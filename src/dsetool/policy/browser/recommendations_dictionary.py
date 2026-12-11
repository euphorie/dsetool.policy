from base64 import b64encode
from dsetool.policy import utils
from euphorie.client import MessageFactory as _
from euphorie.client.browser.pdf import PdfView
from html import escape
from importlib.resources import files
from plone import api
from plone.memoize.view import memoize
from Products.Five import BrowserView
from roman import toRoman
from urllib.parse import quote


class RecommendationsDictionary(BrowserView):
    """Display all recommendations for all modules in a survey."""

    @property
    @memoize
    def country_code(self):
        return self.context.aq_parent.aq_parent.id

    @property
    @memoize
    def cover(self):
        data = (
            files("dsetool.policy.browser")
            .joinpath(f"dictionary_images/cover_{self.country_code}.png")
            .read_bytes()
        )
        return b64encode(data)

    @property
    @memoize
    def logo(self):
        data = (
            files("dsetool.policy.browser")
            .joinpath(f"dictionary_images/logo_{self.country_code}.png")
            .read_bytes()
        )
        return b64encode(data)

    @memoize
    def modules(self):
        return [
            module
            for module in self.context.values()
            if module.title != "label_custom_risks"
        ]

    def get_intro(self, module, idx=0):
        """Return the HTML introduction for a module in the dictionary."""
        part = api.portal.translate(_("label_part", default="Part"))
        heading = f"<h2>{escape(part)} {toRoman(idx + 1)}: {escape(module.title)}</h2>"
        return "\n".join((heading, module.recommendation or ""))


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
