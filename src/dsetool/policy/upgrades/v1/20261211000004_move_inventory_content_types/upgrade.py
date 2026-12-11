from collective.ftw.upgrade import UpgradeStep
from Products.GenericSetup.utils import importObjects


class MoveInventoryContentTypes(UpgradeStep):
    """Update inventory type paths while preserving site-specific settings."""

    def __call__(self):
        types = self.portal.portal_types
        meta_types = {
            "euphorie.choice": "Conditional Dexterity FTI",
            "euphorie.option": "Conditional Dexterity FTI",
            "euphorie.recommendation": "Dexterity FTI",
        }
        for type_id, meta_type in meta_types.items():
            fti = types.getTypeInfo(type_id)
            if fti is None:
                types.manage_addTypeInformation(meta_type, id=type_id)
                context = self.portal_setup._getImportContext("dsetool.policy:default")
                importObjects(types[type_id], "types/", context)
                continue

            name = type_id.split(".")[-1]
            old_module = f"euphorie.content.{name}"
            new_module = f"dsetool.policy.content.{name}"
            for prop in ("schema", "klass"):
                path = fti.getProperty(prop)
                if path and path.startswith(old_module + "."):
                    fti._updateProperty(prop, path.replace(old_module, new_module, 1))

        self.catalog_reindex_objects(
            {"portal_type": list(meta_types)}, idxs=["object_provides"]
        )
