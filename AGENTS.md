# Agent Instructions — Microstock Engine

## Project intent
This repository is a beginner-friendly local Python pipeline for generating one original abstract gradient motion video intended for a seamless loop. The MVP produces a preview, a configurable final MP4, a metadata draft, and a validation report. Human review and any marketplace upload are manual.

## Read first
Before making changes, read `SPEC.md`, `PROGRESS.md`, and `README.md` if present. Inspect the project tree and relevant existing files. Never assume the project is empty. Summarize the current state before proposing edits.

## Scope and safety
- Work only inside the user's selected project directory.
- Do not change Windows/macOS system settings, repair OS, change/install GPU or display drivers, or touch unrelated Odoo/server infrastructure.
- Do not install Python, packages, codecs, command-line tools, or extensions without explicit user approval. First inspect what is already available and explain the least disruptive option.
- Do not access credentials or secrets. Do not add telemetry or send project data anywhere.
- Never upload, publish, or submit renders to any marketplace. The user retains manual control of marketplace review and upload.
- Do not claim marketplace acceptance, legal clearance, or guaranteed commercial eligibility.
- Preserve existing files. Do not silently overwrite source files, configuration, or final renders. Check collisions and ask or select a unique output name.
- Keep all generated media and temporary files in project-owned output/cache locations. Do not delete user data. Clean only clearly identified temporary files created by this project when needed.

## Implementation principles
- Keep the MVP small, local, deterministic, and understandable to a beginner.
- Keep all code cross-platform (Windows PC & macOS MacBook Air): use `pathlib.Path`, UTF-8 encoding, and LF line endings.
- Generate original procedural artwork. Do not incorporate third-party images, music, logos, fonts, or templates unless the user later provides clear rights and asks to use them.
- Make width, height, FPS, duration, and any random seed configurable and validate them before rendering.
- Provide a fast preview route and a separate final output route.
- Design animation timing to wrap periodically so the first/last frame seam is visually smooth. Avoid flashing, abrupt cuts, and unintended text or trademark-like shapes.
- Create a factual metadata draft (title, description, keywords, technical properties); do not invent content claims.
- Validate output presence, dimensions, duration/frame count, FPS, and readability where available. Clearly label unavailable checks instead of silently skipping them.
- Explain errors and next steps in plain language. Prefer a concise number of dependencies and state why each is needed.
- Avoid web servers, databases, cloud services, accounts, marketplace APIs, and unrelated automation in this MVP.
- Do not add or run tests unless the user asks.

## Working method
1. Inspect relevant files and available tools before editing.
2. Describe intended changes and any dependency/install requirement.
3. Ask for approval before installing or making changes outside the selected project.
4. Implement in small, reviewable steps and keep documentation in sync.
5. Perform only the verification needed for the requested deliverable; do not imply checks you did not run.
6. At completion, summarize changed files, outputs, checks performed, and any remaining manual review.

## Cross-device Git sync workflow (Windows PC <-> macOS MacBook Air)
The user develops across a Windows PC and a macOS MacBook Air via GitHub.
- **Start of session**: Check `git status` and pull latest changes (`git pull --ff-only`) if a remote is configured and working tree is clean, then read `PROGRESS.md`.
- **End of every completed task**:
  1. Update `PROGRESS.md` with what was finished, verification performed, and concrete next steps.
  2. Never commit generated videos (`output/`) or virtual environments (`.venv/`). Keep `.gitignore` clean.
  3. Stage source/doc changes, create a clear commit message, and push to GitHub (`git push`) so the user can resume seamlessly on the other device. If no remote or push auth is available yet, state the exact command needed.

## Beginner-facing documentation
Keep a `README.md` with:
- prerequisites already present vs. anything the user must approve/install (Windows & macOS);
- exact commands for preview, final render, metadata, and validation;
- where outputs are saved and how to avoid overwriting;
- cross-device Git sync commands (PC <-> MacBook Air);
- common errors and plain-language fixes;
- manual checks for loop seam, artifacts/banding, compression, flicker, originality/IP, metadata accuracy, and marketplace-specific rules.
