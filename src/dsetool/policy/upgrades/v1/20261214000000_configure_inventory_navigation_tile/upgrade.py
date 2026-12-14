from collective.ftw.upgrade import UpgradeStep
from dsetool.policy.setuphandlers import configure_navigation_tile


class ConfigureInventoryNavigationTile(UpgradeStep):
    """Show the NuPlone navigation tree for choices and options."""

    def __call__(self):
        configure_navigation_tile()
