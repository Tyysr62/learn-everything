from learn_everything.models import ProjectKnowledgePack
from learn_everything.services.prompts import render_prompt


class GenerationService:
    def __init__(self, provider) -> None:
        self._provider = provider

    def _require_project_summary_field(self, pack: ProjectKnowledgePack, field: str) -> str:
        value = pack.project_summary.get(field)
        if not value:
            raise ValueError(f"Missing project summary field: {field}")
        return str(value)

    def generate(self, pack: ProjectKnowledgePack) -> dict[str, str]:
        docs: dict[str, str] = {}
        project_name = self._require_project_summary_field(pack, "root_name")
        project_type = self._require_project_summary_field(pack, "project_type")
        docs[".docs/00-overview.md"] = self._provider.generate_markdown(
            render_prompt(
                "project_summary.md",
                {
                    "project_name": project_name,
                    "project_type": project_type,
                },
            )
        )
        docs[".docs/01-how-to-read-this-project.md"] = "\n".join(
            [
                "# How To Read This Project",
                "",
                "1. Read the overview first.",
                "2. Read prerequisites next.",
                "3. Study modules in the generated order.",
            ]
        )
        docs[".docs/02-prerequisites.md"] = "\n".join(
            ["# Prerequisites", ""] + [f"- {item}" for item in pack.prerequisites]
        )
        docs[".docs/architecture/system-overview.md"] = "\n".join(
            ["# System Overview", ""] + [f"- {item}" for item in pack.execution_flows]
        )
        docs["interviewer/00-interview-guide.md"] = "\n".join(
            ["# Interview Guide", ""] + [f"- {item}" for item in pack.interview_topics]
        )
        docs["interviewer/themes/architecture.md"] = "\n".join(
            ["# Architecture", ""] + [f"- {item}" for item in pack.execution_flows]
        )
        docs["interviewer/star/project-story-bank.md"] = self._provider.generate_markdown(
            render_prompt(
                "star_story.md",
                {
                    "project_name": project_name,
                    "execution_flows": "\n".join(pack.execution_flows),
                },
            )
        )

        for index, module in enumerate(pack.modules, start=1):
            module_slug = f"module-{index:02d}-{module.name}.md"
            docs[f".docs/modules/{module_slug}"] = self._provider.generate_markdown(
                render_prompt(
                    "module_doc.md",
                    {
                        "module_name": module.name,
                        "key_files": "\n".join(module.key_files),
                    },
                )
            )
            docs[f"interviewer/modules/{module_slug}"] = self._provider.generate_markdown(
                render_prompt(
                    "interview_questions.md",
                    {
                        "module_name": module.name,
                        "interview_topics": "\n".join(pack.interview_topics),
                    },
                )
            )
        return docs
