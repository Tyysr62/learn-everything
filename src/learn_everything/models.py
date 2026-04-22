from pathlib import Path

from pydantic import BaseModel, Field


class SourceRef(BaseModel):
    original: str
    kind: str
    local_path: Path


class FileRecord(BaseModel):
    path: str
    language: str
    size: int
    is_test: bool = False


class ModuleRecord(BaseModel):
    name: str
    root_paths: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    key_files: list[str] = Field(default_factory=list)
    depends_on: list[str] = Field(default_factory=list)


class ProjectKnowledgePack(BaseModel):
    source: SourceRef
    project_summary: dict = Field(default_factory=dict)
    tech_stack: dict = Field(default_factory=dict)
    entrypoints: list[str] = Field(default_factory=list)
    files: list[FileRecord] = Field(default_factory=list)
    modules: list[ModuleRecord] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)
    execution_flows: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    interview_topics: list[str] = Field(default_factory=list)
    glossary_terms: list[str] = Field(default_factory=list)
