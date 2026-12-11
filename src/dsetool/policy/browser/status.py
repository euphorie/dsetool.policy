from euphorie.client import utils
from euphorie.client.browser import session
from euphorie.client.model import Choice
from euphorie.client.model import SurveyTreeItem
from euphorie.client.survey import _StatusHelper
from Products.Five import BrowserView
from sqlalchemy import func
from sqlalchemy import orm
from sqlalchemy import sql
from z3c.saconfig import Session


class InventoryStatusRedirect:
    """Send inventory sessions to the status page that counts choices."""

    def __call__(self):
        if getattr(self.context.aq_parent, "tool_type", None) == "inventory":
            if not self.webhelpers.redirectOnSurveyUpdate():
                self.request.response.redirect(
                    f"{self.context.absolute_url()}/@@status_inventory"
                )
            return
        return super().__call__()


class Status(InventoryStatusRedirect, session.Status):
    pass


class RisksOverview(InventoryStatusRedirect, session.RisksOverview):
    pass


class MeasuresOverview(InventoryStatusRedirect, session.MeasuresOverview):
    pass


class StatusInventory(session.SessionMixin, BrowserView, _StatusHelper):
    """Show status information for an inventory tool session."""

    variation_class = "variation-risk-assessment"
    module_url_schema = "{0}/{1}/@@identification"

    def get_module_url(self, module):
        return self.module_url_schema.format(
            self.context.absolute_url(), "/".join(self.slicePath(module.path))
        )

    def get_inventory_status(self):
        session = Session()
        choice_alias = orm.aliased(Choice, name="choice_tree")
        total_query = (
            session.query(SurveyTreeItem, func.count(choice_alias.id))
            .filter(
                SurveyTreeItem.id == choice_alias.parent_id,
            )
            .filter(SurveyTreeItem.session_id == self.context.session.id)
            .filter(SurveyTreeItem.type == "module")
            .filter(choice_alias.condition == None)  # noqa: E711
            .group_by(SurveyTreeItem.id)
        )
        answered = dict(
            total_query.filter(
                sql.or_(
                    choice_alias.postponed == True,  # noqa: E711 E712
                    choice_alias.options.any(),
                )
            )
        )
        total = dict(total_query)
        status = []
        for module in total:
            num_answered = answered.get(module, 0)
            num_unvisited = total[module] - num_answered
            status.append((module, num_answered, num_unvisited))
        return status

    def __call__(self):
        if self.webhelpers.redirectOnSurveyUpdate():
            return
        utils.setLanguage(self.request, self.survey, self.survey.language)
        redirect = self.verify_view_permission()
        if redirect:
            return redirect
        return super().__call__()
