from collective.ftw.upgrade import UpgradeStep


class AllowChoicesInModules(UpgradeStep):
    """Allow choices in modules on existing DS eTool sites."""

    def __call__(self):
        self.install_upgrade_profile()
