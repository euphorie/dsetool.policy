from dsetool.policy.interfaces import IDSEToolPolicyClientLayer
from dsetool.policy.model import Choice
from dsetool.policy.model import Option
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.client import model
from euphorie.client.tests import test_cloning
from plone import api


class InventoryCloningTests(test_cloning.TestCloningViews):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING
    request_layer = IDSEToolPolicyClientLayer

    def test_clone_inventory_choices(self):
        original = model.Session.get(model.SurveySession, 1)
        module = original.children().first()
        submodule = module.addChild(
            model.Module(title="Submodule", module_id="sub", zodb_path="a/sub")
        )
        choice = submodule.addChild(
            Choice(title="Choice", zodb_path="a/sub/choice", condition="a/option")
        )
        root_choice = original.addChild(Choice(title="Root choice", zodb_path="b"))
        choice.options.append(Option(zodb_path="a/sub/choice/option"))
        model.Session.flush()
        traversed = self.portal.client.nl.ict[
            "software-development"
        ].restrictedTraverse("++session++1")
        with api.env.adopt_user(user=self.john):
            with self._get_view("clone-session", traversed) as view:
                clone = view.get_cloned_session()

        model.Session.flush()
        cloned_root_choice = clone.children().filter_by(type="choice").one()
        self.assertIsNone(cloned_root_choice.parent_id)
        self.assertNotEqual(cloned_root_choice.id, root_choice.id)
        self.assertEqual(cloned_root_choice.zodb_path, root_choice.zodb_path)
        self.assertEqual(cloned_root_choice.options, [])
        cloned_module = clone.children().filter_by(type="module").one()
        cloned_submodule = cloned_module.children().filter_by(type="module").one()
        cloned_choice = cloned_submodule.children().filter_by(type="choice").one()
        self.assertEqual(cloned_submodule.parent_id, cloned_module.id)
        self.assertEqual(cloned_choice.parent_id, cloned_submodule.id)
        self.assertEqual(cloned_choice.condition, choice.condition)
        self.assertEqual(cloned_choice.session_id, clone.id)
        self.assertEqual(
            [option.zodb_path for option in cloned_choice.options],
            ["a/sub/choice/option"],
        )
        self.assertNotEqual(cloned_choice.options[0].id, choice.options[0].id)
