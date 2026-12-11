from collective.ftw.upgrade import UpgradeStep


class RegisterInventoryToolType(UpgradeStep):
    """Register the inventory tool type for existing DS eTool sites."""

    def __call__(self):
        self.install_upgrade_profile()
