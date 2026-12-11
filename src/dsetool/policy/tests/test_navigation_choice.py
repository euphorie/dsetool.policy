from dsetool.policy.interfaces import IDSEToolPolicyClientLayer
from dsetool.policy.model import Choice
from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.client import model
from euphorie.client import navigation
from euphorie.client.browser.risk import ActionPlanView
from euphorie.client.tests.test_navigation import createSurvey
from euphorie.testing import EuphorieIntegrationTestCase


class ActionPlanNavigationTests(EuphorieIntegrationTestCase):
    """Test if the filter determining which modules and choices to show during
    the action plan phase are correct."""

    layer = DSETOOL_POLICY_INTEGRATION_TESTING

    def filter(self):
        return ActionPlanView.question_filter

    def testSkipModuleWithoutChoices(self):
        session, survey = createSurvey()
        mod1 = model.Module(
            title="Module 1", module_id="1", zodb_path="1", skip_children=False
        )
        survey.addChild(mod1)
        mod11 = model.Module(
            title="Module 1.1", module_id="11", zodb_path="1/1", skip_children=False
        )
        mod1.addChild(mod11)
        self.assertEqual(navigation.FindNextQuestion(mod1, survey, self.filter()), None)

    def testSkipModuleIfNoChoicesPresent(self):
        session, survey = createSurvey()
        mod1 = model.Module(
            title="Module 1", module_id="1", zodb_path="1", skip_children=False
        )
        survey.addChild(mod1)
        mod11 = model.Module(
            title="Module 1.1", module_id="11", zodb_path="1/1", skip_children=False
        )
        mod1.addChild(mod11)
        c111 = Choice(title="Choice 1.1.1", zodb_path="1/1/1")
        mod11.addChild(c111)
        self.assertEqual(navigation.FindNextQuestion(mod1, survey, self.filter()), None)

    def testSkipChoiceIfNotPresent(self):
        session, survey = createSurvey()
        mod1 = model.Module(
            title="Module 1", module_id="1", zodb_path="1", skip_children=False
        )
        survey.addChild(mod1)
        c11 = Choice(title="Choice 1.1", zodb_path="1/1")
        mod1.addChild(c11)
        self.assertEqual(navigation.FindNextQuestion(mod1, survey, self.filter()), None)


class GetTreeDataTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING
    request_layer = IDSEToolPolicyClientLayer

    def createSqlData(self):
        self.request = self.get_client_request()
        self.session, self.survey = createSurvey()
        self.survey.restrictedTraverse = lambda x: None
        self.request.survey = self.survey
        self.survey.absolute_url = lambda self=None: "http://nohost"
        self.session.flush()
        self.mod1 = self.survey.addChild(
            model.Module(title="module 1", module_id="1", zodb_path="a")
        )
        self.c1 = self.mod1.addChild(Choice(title="question 1", zodb_path="a/b"))
        self.session.flush()

    def testMinimalTree(self):
        self.createSqlData()
        data = navigation.getTreeData(self.request, self.c1, survey=self.survey)
        self.assertTrue(isinstance(data, dict))
        children = data["children"]
        self.assertEqual(len(children), 1)
        mod1 = children[0]
        self.assertEqual(mod1["id"], self.mod1.id)
        self.assertEqual(mod1["type"], "module")
        self.assertEqual(mod1["number"], "1")
        self.assertEqual(mod1["title"], "module 1")
        self.assertEqual(mod1["current"], False)
        self.assertEqual(mod1["current_parent"], True)
        self.assertEqual(mod1["leaf_module"], True)
        self.assertEqual(mod1["active"], True)
        self.assertEqual(mod1["class"], "active current_parent")
        self.assertEqual(mod1["url"], "http://nohost/1/@@identification")
        self.assertEqual(len(mod1["children"]), 1)
        c1 = mod1["children"][0]
        self.assertEqual(c1["id"], self.c1.id)
        self.assertEqual(c1["type"], "choice")
        self.assertEqual(c1["number"], "1.1")
        self.assertEqual(c1["title"], "question 1")
        self.assertEqual(c1["current"], True)
        self.assertEqual(c1["active"], False)
        self.assertEqual(c1["class"], "current")
        self.assertEqual(c1["url"], "http://nohost/1/1/@@identification")
        self.assertEqual(len(c1["children"]), 0)

    def testIncludeChoicesChildrenOfModule(self):
        self.createSqlData()
        data = navigation.getTreeData(self.request, self.mod1, survey=self.survey)
        mod1_data = data["children"][0]
        self.assertEqual(len(mod1_data["children"]), 1)
        self.assertEqual(mod1_data["leaf_module"], True)

    def testIncludeChoicesChildrenOfModuleUnlessSkipped(self):
        self.createSqlData()
        self.mod1.skip_children = True
        data = navigation.getTreeData(self.request, self.mod1, survey=self.survey)
        mod1_data = data["children"][0]
        self.assertEqual(len(mod1_data["children"]), 0)
        self.assertEqual(mod1_data["leaf_module"], False)

    def test_list_sibling_modules_of_parent_if_choice(self):
        self.createSqlData()
        self.mod1.removeChildren()
        mod11 = self.mod1.addChild(
            model.Module(title="module 1.1", module_id="11", zodb_path="a/a")
        )
        mod12 = self.mod1.addChild(
            model.Module(title="module 1.2", module_id="12", zodb_path="a/b")
        )
        c111 = mod11.addChild(Choice(title="question 1.1.1", zodb_path="a/b/c"))
        data = navigation.getTreeData(self.request, c111, survey=self.survey)
        mod1_data = data["children"][0]
        self.assertEqual(len(mod1_data["children"]), 2)
        self.assertEqual(mod1_data["children"][0]["id"], mod11.id)
        self.assertEqual(mod1_data["children"][0]["current_parent"], True)
        self.assertEqual(mod1_data["children"][0]["current"], False)
        self.assertEqual(mod1_data["children"][0]["leaf_module"], True)
        self.assertEqual(mod1_data["children"][0]["active"], True)
        self.assertEqual(mod1_data["children"][1]["id"], mod12.id)
        self.assertEqual(mod1_data["children"][1]["current_parent"], False)
        self.assertEqual(mod1_data["children"][1]["current"], False)
        self.assertEqual(mod1_data["children"][1]["active"], False)

    def testIgnoreSiblingQuestions(self):
        self.createSqlData()
        self.mod1.removeChildren()
        mod11 = self.mod1.addChild(
            model.Module(title="module 1.1", module_id="11", zodb_path="a/a")
        )
        c111 = mod11.addChild(Choice(title="question 1.1.1", zodb_path="a/a/a"))
        self.mod1.addChild(Choice(title="question 1.2", zodb_path="a/b"))
        data = navigation.getTreeData(self.request, c111, survey=self.survey)
        mod1_data = data["children"][0]
        self.assertEqual(len(mod1_data["children"]), 1)
        self.assertEqual(mod1_data["children"][0]["id"], mod11.id)

    def testListRootSiblingModules(self):
        self.createSqlData()
        self.mod1.removeChildren()
        mod11 = self.mod1.addChild(
            model.Module(title="module 1.1", module_id="11", zodb_path="a/a")
        )
        c111 = mod11.addChild(Choice(title="question 1.1.1", zodb_path="a/a/a"))
        mod2 = self.survey.addChild(
            model.Module(title="module 2", module_id="2", zodb_path="b")
        )
        data = navigation.getTreeData(self.request, c111, survey=self.survey)
        self.assertEqual(len(data["children"]), 2)
        self.assertEqual(data["children"][0]["id"], self.mod1.id)
        self.assertEqual(data["children"][0]["current"], False)
        self.assertEqual(data["children"][0]["active"], True)
        self.assertEqual(data["children"][1]["id"], mod2.id)
        self.assertEqual(data["children"][1]["current"], False)
        self.assertEqual(data["children"][1]["active"], False)

    def test_choice_visibility_and_status(self):
        self.createSqlData()
        followup = self.mod1.addChild(
            Choice(
                title="Follow-up",
                zodb_path="a/c",
                condition="a/b/no|a/b/yes",
                postponed=True,
            )
        )

        def entries():
            tree = navigation.getTreeData(self.request, self.mod1, survey=self.survey)
            return [(c["id"], c["class"]) for c in tree["children"][0]["children"]]

        self.assertEqual(entries(), [(self.c1.id, None)])
        self.c1.set_options_by_zodb_path(["a/b/yes"])
        self.assertEqual(
            entries(), [(self.c1.id, "answered"), (followup.id, "answered")]
        )

    def test_root_choice(self):
        self.createSqlData()
        choice = self.survey.addChild(Choice(title="Root choice", zodb_path="b"))
        self.session.flush()
        tree = navigation.getTreeData(self.request, choice, survey=self.survey)
        self.assertEqual(
            [(item["title"], item["current"]) for item in tree["children"]],
            [("module 1", False), ("Root choice", True)],
        )
