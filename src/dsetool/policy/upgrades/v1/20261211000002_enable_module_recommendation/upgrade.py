from collective.ftw.upgrade import UpgradeStep


class EnableModuleRecommendation(UpgradeStep):
    """Enable the recommendation field for existing modules."""

    def __call__(self):
        self.install_upgrade_profile()
