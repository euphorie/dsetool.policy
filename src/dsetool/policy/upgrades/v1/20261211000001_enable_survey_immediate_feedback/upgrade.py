from collective.ftw.upgrade import UpgradeStep


class EnableSurveyImmediateFeedback(UpgradeStep):
    """Enable the immediate feedback setting for existing surveys."""

    def __call__(self):
        self.install_upgrade_profile()
