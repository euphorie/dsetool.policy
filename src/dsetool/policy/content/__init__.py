"""Inventory authoring content types."""

from dsetool.policy.content import choice
from dsetool.policy.content import option
from dsetool.policy.content import recommendation
from plone.app.upgrade.utils import alias_module


# ZODB pickles and existing Dexterity FTIs can reference the pre-move paths.
alias_module("euphorie.content.choice", choice)
alias_module("euphorie.content.option", option)
alias_module("euphorie.content.recommendation", recommendation)
