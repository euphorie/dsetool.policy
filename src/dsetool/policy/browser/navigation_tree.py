from Acquisition import aq_parent
from euphorie.client import model
from euphorie.client import utils
from euphorie.client.model import SurveySession
from euphorie.client.navigation import first
from euphorie.content.interfaces import ICustomRisksModule
from euphorie.content.profilequestion import IProfileQuestion
from plone import api
from Products.Five import BrowserView
from z3c.saconfig import Session


class InventoryNavigationTree(BrowserView):
    """Build the assessment sidebar, including visible inventory choices."""

    def __call__(
        self,
        element=None,
        phase="identification",
        filter=None,
        survey=None,
        no_current=False,
    ):
        if not survey:
            webhelpers = api.content.get_view("webhelpers", self.context, self.request)
            survey = webhelpers._survey
            traversed_session = webhelpers.traversed_session
        else:
            traversed_session = survey

        if not element:
            element = self.context

        title_custom_risks = utils.get_translated_custom_risks_title(self.request)
        root = element
        parents = []
        while root.parent_id is not None:
            parent = Session.get(model.SurveyTreeItem, root.parent_id)
            parents.append(parent)
            root = parent
        parents.reverse()

        def morph(obj):
            number = obj.number
            # The custom risks don't have a real number, but an Omega instead
            if obj.zodb_path.find("custom-risks") > -1:
                num_elems = number.split(".")
                number = ".".join(["Ω"] + num_elems[1:])
            info = {
                "id": obj.id,
                "number": number,
                "title": obj.title,
                "active": (
                    obj.path != element.path and element.path.startswith(obj.path)
                ),
                "current": (obj.path == element.path),
                "current_parent": (obj.path == element.path[:-3]),
                "path": element.path,
                "children": [],
                "type": obj.type,
                "leaf_module": False,
                "depth": obj.depth,
                "url": "{session_url}/{obj_path}/@@{phase}".format(
                    session_url=traversed_session.absolute_url(),
                    obj_path="/".join(obj.short_path),
                    phase=phase,
                ),
                "css_id": "",
            }
            cls = []
            for key in ["active", "current", "current_parent"]:
                if info[key]:
                    if key == "current" and no_current:
                        continue
                    cls.append(key)

            if obj.postponed:
                if obj.type == "choice":
                    cls.append("answered")
                else:
                    cls.append("postponed")
            else:
                if isinstance(obj, model.Risk):
                    if obj.identification or obj.scaled_answer:
                        cls.append("answered")
                    if obj.identification == "no":
                        cls.append("risk")
                    if obj.scaled_answer:
                        info["scaled_answer"] = obj.scaled_answer
                if obj.type == "choice" and obj.options:
                    cls.append("answered")

            info["class"] = cls and " ".join(cls) or None
            return info

        # Result is always pointing to the level *above* the current level.
        # At the end it will be the virtual tree root
        result = {
            "children": [],
            "leaf_module": False,
            "current": False,
            "id": None,
            "title": None,
        }
        result["class"] = None
        children = []
        for obj in element.siblings(filter=filter):
            if not getattr(obj, "is_visible", True):
                continue
            info = morph(obj)
            if obj.type != "risk" and obj.zodb_path.find("custom-risks") > -1:
                info["title"] = title_custom_risks
                info["css_id"] = "other-risks"
            children.append(info)
        result["children"] = children

        if isinstance(element, model.Module):
            # If this is an optional module, check the "postponed" flag.
            # As long as the optional question has not been answered, skip
            # showing its children.
            # Only a "Yes" answer will set skip_children to False
            module = survey.restrictedTraverse(element.zodb_path.split("/"))
            # In the custom risks module, we never skip children
            # Due to historical reasons, some custom modules might be set to
            # postponed. Here, we ignore that setting.
            if ICustomRisksModule.providedBy(module):
                element.skip_children = False
            elif getattr(module, "optional", False) and element.postponed in (
                True,
                None,
            ):
                element.skip_children = True
            if not element.skip_children:
                # For modules which do not skip children, include the list of
                # children.
                me = first(lambda x: x["current"], result["children"])
                children = []
                for obj in element.children(filter=filter):
                    if not getattr(obj, "is_visible", True):
                        continue
                    info = morph(obj)
                    # XXX: The check for SurveySession is due to Euphorie tests which
                    # don't have a proper canonical ZODB survey object and don't test
                    # the following OiRA-specific code.
                    if (
                        obj.depth == 2
                        and not getattr(obj, "is_custom_risk", False)
                        and not isinstance(survey, SurveySession)
                    ):
                        module = survey.restrictedTraverse(obj.zodb_path.split("/"))
                        if IProfileQuestion.providedBy(
                            module
                        ) and not ICustomRisksModule.providedBy(aq_parent(module)):
                            info["type"] = "location"
                            info["children"] = [
                                morph(sub)
                                for sub in obj.children(filter=filter)
                                if getattr(sub, "is_visible", True)
                            ]
                    children.append(info)
                me["children"] = children
                types = {c["type"] for c in me["children"]}
                me["leaf_module"] = "risk" in types or "choice" in types

        elif parents and element.type in ("risk", "choice"):
            # For a risk we also want to include all siblings of its module parent
            parent = parents.pop()
            siblings = []
            for obj in parent.siblings(model.Module, filter=filter):
                if not getattr(obj, "is_visible", True):
                    continue
                info = morph(obj)
                if obj.zodb_path.find("custom-risks") > -1:
                    info["title"] = title_custom_risks
                    info["css_id"] = "other-risks"
                siblings.append(info)
            myparent = first(lambda x: x["active"], siblings)
            myparent["children"] = result["children"]
            myparent["leaf_module"] = True
            result["children"] = siblings

        if parents:
            # Add all parents up to the root
            while len(parents) > 1:
                parent = parents.pop()
                new = morph(parent)
                siblings = []
                if isinstance(parent, model.Module) and parent.depth == 2:
                    module = survey.restrictedTraverse(parent.zodb_path.split("/"))
                    if IProfileQuestion.providedBy(
                        module
                    ) and not ICustomRisksModule.providedBy(aq_parent(module)):
                        new["type"] = "location"
                        # Include the siblings and the first level of the sibling trees
                        # so that they are still visible and browsable from the sidebar.
                        for sibling in parent.siblings(model.Module, filter=filter):
                            if sibling.id == new["id"]:
                                new["children"] = result["children"]
                                siblings.append(new)
                            else:
                                info = morph(sibling)
                                info["type"] = "location"
                                children = []
                                for child in sibling.children(filter=filter):
                                    if not getattr(child, "is_visible", True):
                                        continue
                                    child_info = morph(child)
                                    children.append(child_info)
                                info["children"] = children
                                siblings.append(info)
                if not siblings:
                    new["children"] = result["children"]
                    siblings.append(new)
                result["children"] = siblings

            # Finally list all modules at the root level
            parent = parents.pop()
            roots = []
            for obj in parent.siblings(model.Module, filter=filter):
                info = morph(obj)
                if obj.zodb_path.find("custom-risks") > -1:
                    info["title"] = title_custom_risks
                roots.append(info)

            myroot = first(lambda x: x["active"], roots)
            myroot["children"] = result["children"]
            result["children"] = roots

        return result
