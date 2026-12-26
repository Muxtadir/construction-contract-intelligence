# Release checklist

Rollback reference b46d710d0c9293b906e88fa0b596b62251142d46 on main. Existing checkout clean, fetched origin/main 0 ahead and 0 behind. Docker on Render free, single worker and temporary SQLite.

- [x] Baseline browser check. Dashboard visible after 684 ms in one warm visit. Upload and Create RFI had no effect. Three navigation locators timed out after the RFI view. No keyboard or cold start measurement.
- [x] Audit. Registration trusted client roles. Sessions lacked expiry. Shared fixtures supplied counts, conflicts, approvals and audit entries. Search and upload lacked membership checks. Provider availability was inferred from settings. The cloud build omitted evaluation JSON. UI lacked upload, source links and recovery. Historical false positives C-011 through C-091 at intervals of ten repeat three cross-project pairs. No false negatives.
- [x] Isolate sessions and replace fixture routes
- [x] Process public sources and evaluate
- [x] Exercise browser workflow locally. Check Render separately through /health and the browser
