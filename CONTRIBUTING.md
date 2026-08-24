# Contributing to Odoo Queue Screen

First off, thank you for considering contributing to **Odoo Queue Screen**! It’s people like you who make this tool better for everyone.

By participating in this project, you agree to abide by our code of conduct and coding standards.

---

## 🛠 How Can I Contribute?

### Reporting Bugs
* **Check existing issues:** Before opening a new one, see if the bug has already been reported.
* **Be specific:** Include your Odoo version (e.g., Odoo 19.0 Community/Enterprise), your browser, and clear steps to reproduce the error.
* **Logs are king:** Attach relevant Python tracebacks or JS console errors.

### Suggesting Enhancements
* Use the GitHub "Issues" tab to describe the feature.
* Explain the **use case**—why would this be helpful for other users?

### Submitting Pull Requests (PRs)
1. Fork the repository.
2. Create a branch for your feature (`git checkout -b feature/amazing-feature`).
3. Commit your changes with clear messages.
4. Push to the branch (`git push origin feature/amazing-feature`).
5. Open a Pull Request.

---

## 💻 Coding Standards

To keep the codebase clean and maintainable, we follow the official **Odoo Coding Guidelines**.

### 1. Python Standards
* **PEP8:** All Python code should follow PEP8.
* **Naming:** Use `snake_case` for variables, models, and functions. Use `CamelCase` for classes.
* **Odoo Imports:** Organize imports in the following order:
    1. Standard Python libraries.
    2. Odoo core imports (`from odoo import ...`).
    3. Odoo addon imports.
* **No `cr.execute`:** Avoid raw SQL queries unless absolutely necessary for performance. Use the Odoo ORM.

### 2. JavaScript & OWL (Odoo 19)
* **OWL Framework:** Since this is Odoo 19, use **OWL components** for the queue screen interface. Avoid legacy `Widget` or `WebsiteRootIf` classes.
* **ES6+ Syntax:** Use `const/let`, arrow functions, and template literals.
* **Formatting:** Use 4 spaces for indentation (standard for Odoo JS).

### 3. XML & UI
* **Templates:** Always prefix your XML IDs with the module name to avoid conflicts (e.g., `id="dn_queue_screen.view_config_form"`).
* **Semantic HTML:** Use proper tags (header, section, main) to ensure the queue screen is accessible.
* **Responsiveness:** Ensure any UI changes look good on both 1080p TV screens and smaller tablets.

### 4. Git Commit Messages
We follow a simple prefix system for commits:
* `[FIX]` for bug fixes.
* `[FEAT]` for new features.
* `[REF]` for refactoring code.
* `[STY]` for styling or CSS changes.
* `[DOC]` for documentation updates.

### 5. Automated Validation

Every behavior change must include or update an automated test. Run Ruff on
changed Python files, `git diff --check`, the focused Odoo tests, and relevant
HOOT frontend tests before submitting a change. See the commands in
[README.md](README.md#testing).

---

## 📝 License
By contributing, you agree that your contributions will be licensed under the **LGPL-3 License**.

Thank you for your help!
