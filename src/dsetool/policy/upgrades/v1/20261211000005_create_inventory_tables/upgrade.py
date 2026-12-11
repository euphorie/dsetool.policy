from collective.ftw.upgrade import UpgradeStep
from dsetool.policy.setuphandlers import ensure_inventory_tables


class CreateInventoryTables(UpgradeStep):
    """Create missing tables for inventory assessment answers."""

    def __call__(self):
        ensure_inventory_tables()
