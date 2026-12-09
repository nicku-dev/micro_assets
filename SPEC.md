# Microstock Engine — MVP Starter Specification

## Purpose
Build a small, beginner-friendly Python project that creates one original abstract gradient motion video suitable for human review as a potential microstock submission. The first milestone is a local, repeatable pipeline—not an automated marketplace uploader.

## Starting assumptions and boundaries
- No prior project files are assumed. Inspect the selected project folder before editing; if it is empty, scaffold it. If it contains work, summarize what exists and preserve it.
- Work only inside the user-selected project folder. Do not inspect or modify Windows repair settings, display/GPU drivers, unrelated Odoo/server infrastructure, or other projects.
- Do not install Python, packages, codecs, or other software without asking first. First report what is already available and propose the smallest dependency set.
- Do not upload, publish, or submit anything. Marketplace review and submission remain manual.
- Generate original visuals with code. Do not use third-party images, fonts, music, logos, or templates in this MVP.

## MVP outcome
A user can run one clear command to create:
1. A low-resolution preview video.
2. A final MP4 video with configurable width, height, FPS, and duration.
3. A metadata draft (title, description, keywords, and technical properties).
4. A validation report listing pass/fail checks and any warnings.

The visual is a clean abstract gradient animation designed to loop seamlessly: the first and last frames should match closely. Keep the initial design intentionally simple, polished, and original. Do not claim guaranteed acceptance by any stock marketplace.

## User workflow
1. Open the project folder in Antigravity and read `AGENTS.md` and this specification.
2. Review the existing environment and project files without modifying unrelated settings.
3. Ask before installing missing software or dependencies; give beginner-friendly choices and explain disk/network impact.
4. Configure settings in a small documented config file or command options.
5. Generate a preview, inspect it, and adjust the design/settings.
6. Generate the final MP4 and metadata draft.
7. Run validation and manually inspect the rendered video and metadata.
8. The user decides whether to visit a marketplace and upload manually.

## Functional requirements
### Configuration
- Provide configurable width, height, FPS, and duration.
- Ship conservative defaults suitable for a quick preview; document that marketplace requirements vary and must be checked by the user.
- Validate positive values and sensible ranges before rendering. Explain errors in plain language.
- Keep a preview profile that renders quickly at reduced size and/or FPS, while preserving the intended motion and loop.

### Visual and loop
- Render an original abstract gradient animation using procedural drawing/code.
- Make motion deterministic for a given configuration/seed.
- Ensure the animation phase wraps so the first and final displayed frames are visually continuous. Document the loop method and its limitation (compression may create small differences).
- Avoid flashing, abrupt cuts, accidental text, trademark-like shapes, and unnecessarily rapid motion.

### Outputs
- Use a predictable output structure such as `output/previews/`, `output/final/`, and `output/metadata/`.
- Produce MP4 video and a metadata draft in a human-readable format such as JSON plus a short Markdown summary.
- Never overwrite an existing final file silently. Use a distinct filename or ask the user.
- Keep generated files and cache out of source folders; document cleanup only for project-owned temporary files.

### Validation and review
- Check that output files exist and are non-empty; expected duration/frame count and dimensions match the selected settings; frame rate is as configured; and the MP4 can be opened/probed using tools already available.
- If a check depends on an unavailable utility, report it as “not checked” and explain how to proceed. Do not install a tool automatically.
- Include a manual review checklist: loop seam, banding/artifacts, compression, unintended flicker, originality/IP, metadata accuracy, and marketplace-specific technical rules.
- Validation is not legal advice, a marketplace guarantee, or an automatic upload approval.

## Suggested project layout
```text
microstock-engine/
  AGENTS.md
  README.md
  SPEC.md
  pyproject.toml              # only if an agreed dependency/setup path needs it
  config.example.toml         # or a documented small Python config
  src/microstock_engine/
    __init__.py
    cli.py
    render.py
    metadata.py
    validate.py
  tests/                      # add only if the user asks for tests
  output/                     # generated files; keep out of source control if Git exists
```
Keep architecture small. Avoid adding a web server, database, GUI, cloud service, queue, authentication, or marketplace API for this MVP.

## Suggested implementation sequence
1. Inspect project directory and available Python/runtime tools; report findings.
2. Propose the smallest implementation approach and any dependency/install requirement for approval.
3. Scaffold or adapt the project without discarding existing files.
4. Implement a minimal procedural renderer and preview path.
5. Implement final MP4 encoding using an available and approved path; surface encoder availability clearly.
6. Add metadata draft generation and validation report.
7. Document exact beginner commands, output locations, common errors, and manual review.
8. Summarize files changed, commands used, outputs created, and anything not verified.

## Acceptance checklist
- [ ] A beginner can find the exact command to create a preview and final output.
- [ ] Width, height, FPS, and duration can be changed without editing renderer internals.
- [ ] Preview and final outputs are distinguishable and predictable.
- [ ] The abstract animation is original and intended to loop seamlessly.
- [ ] Metadata is a draft tied to the generated settings.
- [ ] Validation checks are reported clearly, including unavailable checks.
- [ ] Existing files are preserved; no silent overwrite.
- [ ] No software is installed and no files are uploaded without explicit user approval.
- [ ] The user is told that marketplace requirements must be checked manually.
