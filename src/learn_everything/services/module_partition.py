from collections import defaultdict

from learn_everything.models import FileRecord, ModuleRecord


def partition_modules(files: list[FileRecord]) -> list[ModuleRecord]:
    grouped: dict[str, list[FileRecord]] = defaultdict(list)
    for record in files:
        if record.is_test:
            continue
        parts = record.path.split("/")
        if len(parts) >= 3:
            group_name = "-".join(parts[:2])
        elif len(parts) == 2:
            group_name = parts[0]
        else:
            group_name = parts[0].replace(".", "-")
        grouped[group_name].append(record)

    modules: list[ModuleRecord] = []
    for name, records in sorted(grouped.items()):
        modules.append(
            ModuleRecord(
                name=name,
                root_paths=sorted(
                    {
                        "/".join(item.path.split("/")[:-1])
                        if len(item.path.split("/")) >= 2
                        else item.path.split("/")[0]
                        for item in records
                    }
                ),
                responsibilities=[f"Owns files under {name.replace('-', '/')}"],
                key_files=[item.path for item in records[:5]],
                depends_on=[],
            )
        )
    return modules
