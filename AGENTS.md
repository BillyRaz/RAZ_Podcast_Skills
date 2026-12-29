# Working in RAZ Podcast Skills

Read README.md and docs/WORKFLOW.md. Run from the repository root on Windows. Keep source media, model weights, transcripts, bridge logs, project copies and customer-specific paths out of Git. Use private/ for inputs and jobs/ for generated work. Inspect git status and the staged diff before publishing.

For code changes run the synthetic demo and smoke_test.py. Use only the sample data in automated tests. The demo must not require a Premiere connection or download a model.

Treat a live Premiere operation separately from offline rendering. Require an explicit editing request, an unambiguous target and a fresh snapshot. Never change the source project, unlock tracks, force a failed write or overwrite an existing delivery without authorization. Keep native clip identities, double-check links and compare against the original before saving a new review. After timeouts reconcile first. Keep credentials out of profiles and logs.
