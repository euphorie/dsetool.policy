from dsetool.policy.model import Choice
from dsetool.policy.model import Option
from euphorie.client.browser.session import CloneSession
from euphorie.client.browser.session import sql_clone
from euphorie.client.model import Module
from z3c.saconfig import Session


class CloneInventorySession(CloneSession):
    def get_cloned_session(self):
        clone = super().get_cloned_session()
        # The clone keeps the materialized tree paths but has new SQL IDs.
        cloned_modules = {
            module.path: module
            for module in Session.query(Module).filter_by(session=clone)
        }
        original_modules = Session.query(Module).filter_by(session=self.session).all()
        modules_by_old_id = {
            module.id: cloned_modules[module.path] for module in original_modules
        }
        for module in original_modules:
            if module.parent_id is not None:
                modules_by_old_id[module.id].parent_id = modules_by_old_id[
                    module.parent_id
                ].id

        for choice in Session.query(Choice).filter_by(session=self.session):
            new_choice = sql_clone(choice, skip={"id", "session_id", "parent_id"})
            new_choice.session = clone
            if choice.parent_id is not None:
                new_choice.parent_id = modules_by_old_id[choice.parent_id].id
            new_choice.options = [
                Option(zodb_path=option.zodb_path) for option in choice.options
            ]
            Session.add(new_choice)
        return clone
