from dsetool.policy.testing import DSETOOL_POLICY_INTEGRATION_TESTING
from euphorie.testing import EuphorieIntegrationTestCase
from plone.dexterity.utils import createContentInContainer
from zope.component import getUtility
from zope.schema.interfaces import IVocabularyFactory


class ChoiceConditionsVocabularyTests(EuphorieIntegrationTestCase):
    layer = DSETOOL_POLICY_INTEGRATION_TESTING

    def test_only_options_from_the_current_survey(self):
        self.loginAsPortalOwner()
        sector = createContentInContainer(
            self.portal.sectors.nl, "euphorie.sector", title="Sector"
        )
        group = createContentInContainer(sector, "euphorie.surveygroup", title="Group")
        factory = getUtility(
            IVocabularyFactory, name="euphorie.choice_conditions_vocabulary"
        )
        choices = []
        options = []
        for title in ("First", "Second"):
            survey = createContentInContainer(
                group, "euphorie.survey", title=title, tool_type="inventory"
            )
            module = createContentInContainer(survey, "euphorie.module", title="Module")
            choice = createContentInContainer(module, "euphorie.choice", title="Choice")
            option = createContentInContainer(choice, "euphorie.option", title="Option")
            choices.append(choice)
            options.append(option.UID())

        for choice, uid in zip(choices, options):
            self.assertEqual([term.value for term in factory(choice)], [uid])
        self.assertCountEqual([term.value for term in factory()], options)
