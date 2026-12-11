from base64 import b64encode
from euphorie.client import MessageFactory as _
from euphorie.client import model
from euphorie.client.browser.session import Report as EuphorieReport
from html import escape
from importlib.resources import files
from plone import api
from plone.memoize.view import memoize
from Products.Five import BrowserView
from roman import toRoman
from z3c.saconfig import Session


class Report(EuphorieReport):
    def __call__(self):
        if getattr(self.context.aq_parent, "tool_type", None) != "inventory":
            return super().__call__()
        redirect = self.verify_view_permission()
        if redirect:
            return redirect
        if self.webhelpers.redirectOnSurveyUpdate():
            return
        return self.request.response.redirect(
            f"{self.context.absolute_url()}/@@report_inventory"
        )


class InventoryReportBase(BrowserView):
    """Common module headings and country artwork for DS eTool reports."""

    def _image(self, name):
        data = (
            files("dsetool.policy.browser")
            .joinpath(self.image_directory, f"{name}_{self.country_code}.png")
            .read_bytes()
        )
        return b64encode(data)

    @property
    @memoize
    def cover(self):
        return self._image("cover")

    @property
    @memoize
    def logo(self):
        return self._image("logo")

    @memoize
    def modules(self):
        return [
            module
            for module in self.survey.values()
            if module.title != "label_custom_risks"
        ]

    def get_intro(self, module, idx=0):
        """Return the HTML introduction for a report module."""
        part = api.portal.translate(_("label_part", default="Part"))
        heading = f"<h2>{escape(part)} {toRoman(idx + 1)}: {escape(module.title)}</h2>"
        return "\n".join((heading, module.recommendation or ""))


class ReportInventory(InventoryReportBase):
    """Report that combines recommendations according to the options the user has picked
    in the inventory tool."""

    variation_class = "variation-risk-assessment"
    label = "Recommendations report"
    image_directory = "report_images"

    @property
    def survey(self):
        return self.context.aq_parent

    @property
    @memoize
    def sqlsession(self):
        return Session()

    @property
    @memoize
    def session(self):
        return self.context.session

    @property
    @memoize
    def country_code(self):
        return self.context.aq_parent.aq_parent.aq_parent.id

    def get_selected_options(self, module, include_choice=False):
        for choice in module.values():
            # XXX submodules?
            selected_options = []
            for option in choice.values():
                if (
                    f"{module.id}/{choice.id}/{option.id}" in self.selected_paths
                    and option.objectIds()
                ):
                    selected_options.append(option)

            if selected_options:
                if include_choice:
                    yield {"choice": choice, "options": selected_options}
                else:
                    for option in selected_options:
                        yield option

    @property
    @memoize
    def selected_paths(self):
        rows = (
            self.sqlsession.query(model.Option)
            .join(
                model.SurveyTreeItem, model.Option.choice_id == model.SurveyTreeItem.id
            )
            .filter(model.SurveyTreeItem.session_id == self.context.session.id)
        )
        return [row.zodb_path for row in rows]
