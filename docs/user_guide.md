# Microstock Engine — User Guide (Phases 1–6)

## Starting Locally
- **Antigravity IDE (`F5`)**: Select **`Microstock Engine: Full-Stack (API + Dashboard)`** to start FastAPI (`http://127.0.0.1:8000`) and Next.js (`http://localhost:3000`) together.
- **Or Run Task (`Cmd+Shift+B` / `Ctrl+Shift+B`)**: Runs **`Microstock Engine: Start Full-Stack (API + Dashboard)`**.

## End-to-End Workflow (Phases 1–6)
1. **Overview (`/`)**: Inspect real-time counts from SQLite (ideas, jobs, QC failures, waiting for review, approved, ready to upload) and recent audit activities.
2. **Idea Research (`/research`)**: Capture manual ideas or run AI-assisted research (works offline without an API key via `local_heuristic`; optional external provider via `.env`).
3. **Idea Library (`/ideas`)**: Search, filter, prioritize, and select ideas.
4. **Creative Briefs (`/briefs`)**: Configure concept, visual style, color palette, resolution (even dimensions), FPS, duration, and loop requirements.
5. **Templates (`/templates`) & Production Queue (`/production`)**: Launch render jobs using the original Remotion `AbstractGradient` template (or Python procedural engine), monitor progress, cancel/retry, and inspect logs.
   - When a render finishes, the worker automatically runs **FFprobe Technical QC**, generates a web preview MP4 and JPEG thumbnail via **FFmpeg**, creates an editable **Metadata Studio** draft (Adobe Stock & Pond5), and moves passing versions to `NEEDS_REVIEW`.
6. **Review Center (`/review` and `/review/[versionId]`)**:
   - Filter and search asset versions awaiting review (or inspect previously approved/rejected/revision versions).
   - Open a version to watch the video preview (with **Loop playback** toggle and full-render switcher), inspect the Creative Brief, and check Technical QC vs. manual Visual QC.
   - Edit Title, Description, Keywords, Adobe Stock metadata, and Pond5 metadata and click **Save Metadata Draft**.
   - Make a decision:
     - **Approve**: Enabled only when Technical QC is `passed` and Metadata passes validation. Copies the rendered MP4 to `data/assets/approved/` without touching original files.
     - **Request Revision**: Requires a revision note; marks the version `REVISION_REQUIRED`.
     - **Reject**: Requires a rejection reason; marks the version `REJECTED` (cannot be uploaded).
   - Once **Approved**, you can click **Mark Ready to Upload** (`READY_TO_UPLOAD`) to prepare the asset for manual marketplace submission.
   - Inspect **Version History** at the bottom of the Review Detail page to view or download any previous version.

7. **Marketplace Operations (`/marketplace`, `/marketplace/submissions`, `/marketplace/performance`, `/marketplace/analytics`)**:
   - **Overview (`/marketplace`)**: Compare Adobe Stock vs Pond5 totals, downloads, and per-currency revenue (manual records only).
   - **Submissions (`/marketplace/submissions` & `/marketplace/submissions/[submissionId]`)**: Create independent submissions for Adobe Stock and Pond5 from approved asset versions only; transition through `READY -> SUBMITTED -> IN_REVIEW -> ACCEPTED` or `REJECTED` (mandatory reason & category, with editable category that preserves original reason).
   - **Performance Tracker (`/marketplace/performance`)**: Manually record downloads, revenue, and ISO currency per reporting period (`YYYY-MM`); edit existing periods explicitly or soft-delete with full audit logging.
   - **Analytics (`/marketplace/analytics` & `/analytics`)**: View period trends, Adobe Stock vs Pond5 comparison, acceptance/rejection rates, top categories, most downloaded assets, and rejection category distribution. Different currencies are always displayed separately.

## Latest Verification Results (Phase 7)
- **Backend tests (`pytest -v`)**: **19/19 passed** (Phases 1–7 including approved-only submission enforcement, independent Adobe Stock & Pond5 tracking, duplicate prevention, invalid transition blocking, currency separation, historical periods, and analytics).
- **Frontend checks (`npm run lint`, `tsc --noEmit`, `npm run build`)**: **0 ESLint errors, 0 TypeScript errors**, all 19 routes built cleanly.

