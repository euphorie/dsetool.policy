from euphorie.content.utils import ToolTypesInfo


class DSEToolTypesInfo(ToolTypesInfo):
    def __call__(self):
        tool_types = super().__call__().copy()
        for name in ("classic", "existing_measures"):
            tool_types[name] = dict(tool_types[name], allow_choice=False)
        tool_types["inventory"] = {
            "title": "Inventory tool with generic choices instead of risks",
            "description": "",
            "allow_choice": True,
        }
        return tool_types


tool_types_info = DSEToolTypesInfo()
