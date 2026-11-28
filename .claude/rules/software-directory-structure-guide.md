---
trigger: manual
---

# 🏗️ Symphysis Project Structure & Architecture Ruleset

This ruleset defines the **official standards for organizing, structuring, and maintaining** this project.
It ensures **consistency, scalability, and clarity** across the repository.

---

## 📘 Documentation Requirements

- Maintain `/docs` for:
  - Architecture diagrams  
  - API specs  
  - Developer guides  
  - Design decisions
- Always update documentation after structural or architectural changes.
- Include `CONTRIBUTING.md` describing rules, naming, and structure.

**Documentation Standards:**
  - Use Markdown for all documentation
  - Include code examples with syntax highlighting
  - Keep diagrams as code (Mermaid, PlantUML, XML, draw.io) when possible
  - Version documentation alongside code
  - Update docs in the same PR as code changes
  - You do not make new unneccessary document to show what changes you have done unless specifically asked to do so. Best is to update the existing document to show what changes you have done.
  - Development changes to be in changelog.md file and not in README.md file. Any error or bugfix can be in diagnostics.md file. Any new feature can be in feature.md file. Any new model can be in model.md file. Any new prompt can be in prompt.md file. Any new architecture can be in architecture.md file. These are all to be in the development folder in the docs folder. 
  - In case these documents are too big to read, you can split them into smaller documents like changelog-1.md, changelog-2.md and so on and read them. You can write them in same way if they are too big to read. But do not make multiple readme.md file in every folder.
  - **README.md naming rule (mandatory):** There must be exactly ONE `README.md` file per project, located at the project root. Any documentation file in a subdirectory that you might be tempted to name `README.md` must instead be named descriptively after the folder's purpose and topic, e.g. `trust-scenarios-overview.md`, `agent-card-schema-guide.md`, `hierarchical-bwm-notes.md`. Use lowercase-hyphenated names that describe what the file covers. Never create `README.md` inside any subdirectory; only at the repository root.
  - The main Readme.md file should give the over view of the project and point to specific documents in docs folder which has the deeper details like installation, deployment, configurations, tests, errorhandling etc.
---

Layout, project-type additions, architecture patterns, naming, ownership, `.gitignore`, scaling and the review checklist are path-scoped (load on source, test, config and build files): `software-directory-structure-detail.md`. **Read the relevant file before that kind of task.**
