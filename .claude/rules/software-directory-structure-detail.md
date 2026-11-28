---
paths:
  - "src/**"
  - "tests/**"
  - "config/**"
  - "scripts/**"
  - "assets/**"
  - "**/*.py"
  - "**/*.js"
  - "**/*.ts"
  - "**/*.tsx"
  - "**/*.java"
  - "**/setup.py"
  - "**/pyproject.toml"
  - "**/package.json"
  - ".gitignore"
  - "**/OWNERS.md"
  - "**/CONTRIBUTING.md"
---

# Project Structure Detail (detail of `software-directory-structure-guide.md`)

> **On-demand detail.** This file is path-scoped: Claude Code loads it only when a matching file is read or edited. Read it directly before starting a task of this kind even if no matching file has been opened yet. Split out of the always-on rule set on 2026-10-14 (mirroring project-veritas) to stay under the 150k-char instruction limit; content is unchanged.

## 🌍 Core Principles

- **Separation of Concerns:** Code, configuration, documentation, and assets must reside in clearly distinct directories.  
- **Consistency:** Follow the same directory and naming conventions across all projects.  
- **Scalability:** Structure should support incremental growth without refactoring.  
- **Readability:** Anyone new should locate key modules within 1 minute of opening the repo.

---

## 🧭 Universal Directory Pattern

Each project **must follow this base layout**:

```
project-root/
├── src/           # Main application source
│   ├── components/  # Reusable UI/logic components
│   ├── services/    # Business logic, API handlers
│   ├── utils/       # Helper functions, constants
│   ├── models/      # Domain or data models
│   └── main/        # Entry points or executables
│
├── tests/         # Unit & integration tests
├── docs/          # Architecture, API, usage guides
├── config/        # Environment & build configs
├── scripts/       # Deployment & automation scripts
├── assets/        # Static files (images, fonts, etc.)
├── build/         # Generated or compiled output
└── README.md
```

**Rules:**
- Do not create unused or placeholder directories.  
- `/build`, `/dist`, `/target`, and dependency folders must be in `.gitignore`.  
- `/src` is mandatory for all application logic.

---

## 🧩 Project-Type Specific Additions

**Python Projects**
```
├── src/mypackage/
│   ├── __init__.py
│   ├── core/
│   ├── api/
│   └── utils/
├── tests/
├── requirements.txt
└── setup.py
```
- Include `__init__.py` in all Python package folders.
- Mirror source folder structure under `/tests`.

**JavaScript/Node.js Projects**
```
├── src/
│   ├── components/
│   ├── services/
│   ├── hooks/
│   ├── styles/
│   └── index.js
├── public/
└── package.json
```
- Keep static assets under `/public`.  
- Environment template files must be named `.env.example`.

**Java or .NET Projects**
Follow their native conventions (`/src/main/java/…`, `/src/main/resources/`, etc.).

## 🏗️ Advanced Architecture Patterns

### Feature-Based Structure
```
src/
├── features/
│   ├── auth/
│   ├── dashboard/
│   └── reports/
├── shared/
│   ├── components/
│   ├── hooks/
│   └── utils/
└── core/
    ├── api/
    └── routing/
```
✅ Use when your app has independent, modular features.  
🚫 Don’t mix unrelated logic under `/features`.

### Layered Architecture
```
src/
├── presentation/   # UI, controllers
├── application/    # Use-cases, DTOs
├── domain/         # Entities, business logic
└── infrastructure/ # External systems (DB, APIs, logs)
```
Use this pattern for large enterprise or DDD-style systems.

---

## 🧱 Directory Naming Rules

- Use **lowercase with hyphens** for folder names (`data-models`, `api-clients`).  
- Avoid ambiguous directories like `/misc`, `/helpers`, `/tmp`.  
- Group files that change together in one directory (principle of *locality of behavior*).  
- Maximum nesting: **3 levels deep**.

---

## 🧠 Code Ownership & Team Conventions

- Each major feature or module should have a **designated owner** in `OWNERS.md`.  
- Shared utilities must live under `/shared` or `/common`, not under feature folders.  
- Each project must include a short section in `README.md` describing:
  - Directory structure
  - Naming conventions
  - Build commands

---

## ⚙️ .gitignore Standards

Every repository must include:
```
# Dependencies
node_modules/
vendor/

# Build outputs
dist/
build/
target/
*.pyc
__pycache__/

# Environment files
.env
.env.local

# IDE & OS
.vscode/
.idea/
.DS_Store
Thumbs.db
```

---

## 🧰 Scaling Guidelines

- Start with a minimal structure; **add directories only when needed.**
- Refactor the structure when:
  - Files become hard to find
  - Multiple teams modify the same folders
  - Directories exceed 20 files

---

## ✅ Review Checklist

- [ ] Project follows base directory structure  
- [ ] `.gitignore` covers build, env, and dependency artifacts  
- [ ] No excessive nesting or ambiguous folder names  
- [ ] README explains structure and ownership  
- [ ] Documentation updated under `/docs`  
- [ ] Project build/test workflow validated  

---

### 🌊 Remember: “A clean structure is self-documenting. Your project should explain itself without opening a single file.”
