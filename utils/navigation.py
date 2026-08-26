VALID_SECTIONS = {
    "dashboard",
    "kanban",
    "calendar",
    "task-list",
    "add-task",
}


def get_active_section(args):
    section = args.get("section", "dashboard")

    if not isinstance(section, str):
        return "dashboard"

    section = section.strip()

    if section not in VALID_SECTIONS:
        return "dashboard"

    return section
