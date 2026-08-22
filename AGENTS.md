# Project Instructions

These instructions apply to the entire `odoo_queue_screen` repository.

## Code quality

- Keep Python, JavaScript, SCSS/CSS, CSV, and XML consistently formatted and
  compatible with the repository's configured linters and Odoo 19 conventions.
- Prefer clear, maintainable code over clever shortcuts.
- Treat all route parameters, access tokens, record IDs, media values, and
  browser event payloads as untrusted input.
- Preserve multi-company isolation and apply the least privilege required.
- Do not introduce inline JavaScript or CSS into server-rendered templates.
- Add or update automated tests with every behavior change.
- Run the relevant focused tests and static validation before handing off a
  section for review.

## Delivery workflow

- Implement the approved improvement plan one section at a time.
- Stop after each section so the maintainer can review it before continuing.
- Do not mix unrelated cleanup into the current section.
- Commit a section only after its relevant tests and validation pass and the
  maintainer approves the changes.
- Give every commit a concise subject describing the feature or update and a
  short body summarizing its important details.
- Add `Co-authored-by: Codex <codex@openai.com>` to every commit created by
  Codex.
