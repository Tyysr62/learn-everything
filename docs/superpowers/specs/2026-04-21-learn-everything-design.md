# Learn Everything Design

Date: 2026-04-21
Status: Approved for spec drafting
Scope: First-version design for a Python CLI that analyzes a public GitHub repository URL or a local project path and generates modular learning documentation plus interview preparation materials.

## 1. Problem Statement

Developers often find it difficult to study an unfamiliar repository from zero and then translate that understanding into interview-ready project narratives. Existing tools usually do one of two things poorly:

- summarize code without building a learning path
- generate interview questions without grounding answers in real project structure

This project solves both problems through one pipeline. Given either a public GitHub repository URL or a local filesystem path, it produces:

- `/.docs`: a structured Markdown learning system that teaches the project from zero, module by module
- `/interviewer`: a structured Markdown interview-prep system with high-frequency questions, deep follow-up questions, and detailed STAR-based answers grounded in the project

## 2. Goals

The first version must:

- accept a public GitHub repository URL or a local project path
- analyze the repository structure and infer meaningful learning modules
- generate beginner-to-advanced project learning documentation in Markdown
- generate interview materials in Markdown, including module-specific questions, theme-based questions, and reusable STAR story assets
- use an LLM as the core generation engine while preserving structure through static analysis
- support reruns with cached intermediate artifacts

The first version will not:

- support private repository authentication
- provide a web UI
- export to DOCX or PDF
- support multi-repository combined analysis
- build an exact full-project call graph for every language
- claim business facts or metrics that cannot be supported by repository evidence

## 3. Users And Success Criteria

Primary users:

- developers trying to learn an unfamiliar project from scratch
- developers preparing to explain a project in interviews
- self-learners who need a guided reading order rather than raw source code

Success criteria:

- a user can run one CLI command and receive a coherent learning package plus interview package
- the generated modules match real project boundaries closely enough that a developer can navigate the repository from the docs
- interview answers are specific, detailed, and grounded in project evidence rather than generic templates
- rerunning the tool is stable and debuggable through cached analysis and prompt logs

## 4. Recommended Architecture

Recommended approach: static analysis plus LLM generation.

Alternative approaches considered:

1. Pure LLM generation
Fastest to build, but unstable on large repositories and weak at preserving consistent module boundaries.

2. Static analysis plus LLM generation
Best balance between quality, control, extensibility, and implementation scope. This is the recommended architecture.

3. Knowledge-graph-first architecture
Highest long-term ceiling, but too heavy for a first version and likely to delay usable output.

## 5. System Overview

The CLI is a pipeline with four layers:

1. Input Layer
Normalizes input from a public GitHub URL or local path into a local analysis workspace.

2. Analysis Layer
Builds a structured understanding of the repository, including project type, directory structure, dependencies, modules, entry points, and learning prerequisites.

3. Generation Layer
Uses the structured analysis plus source excerpts to drive LLM generation of learning documents and interview materials.

4. Assembly Layer
Writes final Markdown outputs, stores intermediate artifacts, and records manifests, prompt logs, and failure state.

## 6. CLI Shape

The first version should expose one main command:

```bash
learn-everything generate <source>
```

Recommended options:

```bash
learn-everything generate <source> \
  --output ./out \
  --model gpt-5 \
  --provider openai \
  --language zh-CN \
  --max-files 1200 \
  --resume \
  --verbose
```

Supported first-version options:

- `--output`: output directory
- `--model`: model identifier
- `--provider`: model provider identifier
- `--language`: generated content language, default `zh-CN`
- `--max-files`: file-analysis cap for very large repositories
- `--include`: analyze only selected paths
- `--exclude`: skip selected paths
- `--resume`: reuse previous analysis and generation artifacts where safe
- `--verbose`: emit detailed logs

The CLI intentionally avoids multiple high-level actions in version one. The priority is output quality, not CLI surface area.

## 7. Output Structure

The generated output is organized into three roots:

```text
output/
  .docs/
    00-overview.md
    01-how-to-read-this-project.md
    02-prerequisites.md
    modules/
      module-01-<name>.md
      module-02-<name>.md
    architecture/
      system-overview.md
      key-flows.md
      dependencies.md
    glossary/
      terms.md
    roadmap/
      beginner-path.md
      advanced-path.md

  interviewer/
    00-interview-guide.md
    modules/
      module-01-questions.md
      module-02-questions.md
    themes/
      architecture.md
      performance.md
      reliability.md
      engineering-tradeoffs.md
    star/
      project-story-bank.md
      key-challenges.md
      highlights.md

  .learn-everything/
    analysis.json
    manifest.json
    prompts/
    logs/
```

Rationale:

- `/.docs` exists to teach the project from zero, not just to summarize code
- `/interviewer` exists to support real interview preparation, not only a question dump
- `/.learn-everything` stores internal artifacts needed for resume, debugging, repeatability, and later incremental generation

## 8. Analysis Layer Design

The analysis layer must produce a structured `Project Knowledge Pack`, not just a file list.

### 8.1 Analysis Steps

1. Repository normalization
Clone a public GitHub repository into a temporary workspace or validate a local path and create an analysis context.

2. Structural scan
Identify languages, frameworks, package managers, dependency files, configuration files, README files, scripts, tests, and likely entry points.

3. Module partitioning
Infer meaningful learning modules using directory boundaries, import patterns, naming conventions, configuration boundaries, entry paths, and inferred responsibilities. Module partitioning must not rely only on top-level directories.

4. Semantic extraction
For each module, extract responsibilities, core files, major classes or functions, typical flow, dependency relationships, operational risks, and likely interview discussion points.

5. Knowledge-gap completion
Infer prerequisite concepts, missing background knowledge, and likely interview follow-up areas needed for a from-zero learning experience.

### 8.2 Knowledge Pack Shape

The first version should materialize a structured artifact comparable to:

```json
{
  "project_summary": {},
  "tech_stack": {},
  "entrypoints": [],
  "modules": [],
  "dependencies": [],
  "execution_flows": [],
  "prerequisites": [],
  "interview_topics": [],
  "glossary_terms": []
}
```

This schema can evolve, but the contract is important: one stable intermediate representation should feed both learning-doc generation and interview generation.

## 9. Generation Layer Design

The generation layer should operate in stages rather than via one monolithic prompt.

### 9.1 Project-Level Generation

Generate global documents such as:

- `.docs/00-overview.md`
- `.docs/01-how-to-read-this-project.md`
- `.docs/02-prerequisites.md`
- `.docs/architecture/system-overview.md`
- `.docs/roadmap/beginner-path.md`

### 9.2 Module-Level Generation

For each inferred module, generate:

- one learning document in `/.docs/modules/`
- one interview document in `/interviewer/modules/`

This keeps context manageable, makes retries cheap, and reduces inconsistency across large repositories.

### 9.3 Theme-Level Interview Generation

Generate cross-cutting interview materials from project-wide evidence, including:

- architecture
- performance
- reliability
- engineering trade-offs
- testing strategy
- dependency management

## 10. Learning Documentation Template

Each module document in `/.docs/modules/` should follow a stable structure:

1. Module purpose
What problem the module solves and why it exists.

2. What you need to know first
Beginner-friendly explanations of prerequisite concepts.

3. Directory and core files
Only the important files and what each one contributes.

4. Core flow
How the module behaves step by step, including inputs, outputs, and key transitions.

5. Key code roles
Important classes, functions, data structures, configuration points, and interfaces.

6. Design reasoning
Why this shape exists, what alternatives were possible, and what trade-offs are visible.

7. Pitfalls and misunderstandings
What a new reader is likely to misread or miss.

8. Learning check questions
Self-test prompts to confirm understanding.

Project-level learning documents should also provide:

- reading order
- overall architecture understanding
- glossary
- beginner and advanced learning roadmaps

## 11. Interview Material Template

Interview materials should be organized into:

- module-level question sets
- theme-level question sets
- STAR story assets

Each interview question should include:

- the question
- what it is testing
- a short-answer version
- a detailed answer
- likely follow-up questions
- project evidence to anchor the answer
- risk points where a candidate could sound vague or overclaim

## 12. STAR Asset Strategy

STAR should not be generated independently for every question. That approach produces generic or inconsistent answers.

Instead, the system should first generate reusable project story assets in:

- `interviewer/star/project-story-bank.md`
- `interviewer/star/key-challenges.md`
- `interviewer/star/highlights.md`

Each story asset should include:

- `Situation`: the context and background
- `Task`: the concrete objective or responsibility
- `Action`: the specific steps taken
- `Result`: the outcome, ideally with measurable impact when repository evidence supports it
- `Follow-up`: what could be improved next time
- `Reusable question types`: which interview prompts this story can answer

Generated answers must remain evidence-grounded. If the repository does not support a concrete business metric, the answer should describe engineering outcomes or expected impact instead of fabricating numbers.

The system should support two answer styles:

- written detailed answer
- spoken interview answer draft

This keeps STAR structure internally explicit while making final answers sound more natural.

## 13. Configuration Design

The first version should support a project configuration file:

```toml
learn_everything.toml
```

Suggested configuration domains:

- default provider and model
- ignored directories
- content language
- module naming strategy
- interview follow-up depth
- whether spoken-answer drafts are generated
- output directory conventions

CLI flags temporarily override configuration-file defaults.

## 14. Prompting Strategy

Prompt templates should be task-specific and stored as artifacts for debugging and iteration.

Recommended prompt task categories:

- `project-summary`
- `module-summary`
- `learning-doc-generation`
- `interview-question-generation`
- `star-story-extraction`
- `theme-level-interview-generation`

Prompt inputs and outputs should be logged under:

- `.learn-everything/prompts/`
- `.learn-everything/logs/`

This is necessary for quality tuning, reproducibility, and failure analysis.

## 15. Error Handling And Recovery

The system must treat failures as partial and recoverable whenever possible.

### 15.1 Input Failures

- invalid path
- failed GitHub clone
- unsupported or empty source

### 15.2 Analysis Failures

- unreadable file encoding
- large or binary-heavy repository
- uncertain module boundaries
- unsupported language heuristics

### 15.3 Generation Failures

- provider timeout
- malformed model response
- partial module generation failure
- prompt overflow

### 15.4 Recovery Rules

- failures in one module must not prevent generation of other modules
- final manifests should record which artifacts succeeded, failed, or were skipped
- reruns should be able to resume from cached analysis where safe

## 16. Testing Strategy

The first version should be designed for testability, even if not every feature is fully covered on day one.

Recommended test categories:

- unit tests for input normalization, file classification, and configuration parsing
- unit tests for module partitioning heuristics
- snapshot tests for structured analysis outputs on sample repositories
- integration tests for end-to-end generation with mocked model responses
- regression tests for output layout and manifest production

For live-provider integration, use opt-in tests only. Core CI should not depend on live LLM calls.

## 17. Scope Boundaries For Version One

Version one explicitly includes:

- Python CLI implementation
- public GitHub URL input
- local path input
- Markdown output only
- structured project analysis
- modular learning-doc generation
- modular interview generation
- STAR asset generation
- caching and rerun support

Version one explicitly excludes:

- private repository authentication
- web application UI
- DOCX or PDF export
- multi-repository analysis
- generalized exact cross-language call-graph construction
- unsupported claims about business outcomes

## 18. Key Risks And Mitigations

Risk: module partitioning may not match human intuition.
Mitigation: combine multiple heuristics, preserve module metadata, and allow future manual override.

Risk: generated interview content may sound generic.
Mitigation: require project evidence and generate reusable STAR assets before question-level answers.

Risk: large repositories may exceed practical context budgets.
Mitigation: use staged generation, file caps, targeted excerpts, and resumable artifacts.

Risk: users may misinterpret generated content as guaranteed factual business history.
Mitigation: keep answers grounded in repository evidence and label inferred statements as such in future implementation.

## 19. Implementation Recommendation

Build the project as a Python package with a single `generate` command, a structured analysis pipeline, and staged LLM-backed content generation. The architecture should optimize first for output quality and repeatability rather than feature breadth.

This project is best understood as a project-learning and interview-asset generator, not merely a repository summarizer.
