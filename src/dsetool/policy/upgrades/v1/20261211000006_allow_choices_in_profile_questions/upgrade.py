from collective.ftw.upgrade import UpgradeStep


class AllowChoicesInProfileQuestions(UpgradeStep):
    """Allow inventory profile questions to contain choices."""

    def __call__(self):
        self.install_upgrade_profile()
