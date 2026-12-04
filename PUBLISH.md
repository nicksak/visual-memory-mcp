# Maintainer checklist (before public release)

1. Review the source and MIT license. Confirm you have authority to release all files and are comfortable maintaining the project. The initial code is AI-assisted.
2. Run the tests on your Mac; exercise Vision OCR and connect to a real MCP client with synthetic, non-sensitive screenshots. Fix failures and record the actual results.
3. Create a new empty GitHub repository under your own account, suggested name `visual-memory-mcp`. Do not create a README or license on GitHub if using the local files. Start private if you want to review the repository first.
4. From the extracted project directory, check the exact files before committing:

```sh
git init -b main
git add README.md CONTRIBUTING.md PUBLISH.md LICENSE .gitignore .github visual_memory.py vision_ocr.swift tests/test_visual_memory.py
git diff --cached --stat
git diff --cached
git commit -m "Initial AI-assisted Visual Memory MCP prototype"
git remote add origin https://github.com/nicksak/visual-memory-mcp.git
git push -u origin main
```

Authenticate to GitHub with your usual supported method. If you already initialized a repo or used a different name, adjust the commands accordingly. Review GitHub Actions results; do not claim macOS tests passed until they have. Switch to public only when you are ready. Keep screenshots, database files and personal configurations out of the repo.

5. Publish a first release only after validation. Describe the software honestly, request real feedback from users who may benefit, and maintain it. A new repository without demonstrated impact may not qualify for Anthropic's open-source program. Do not manufacture stars, PRs, downloads, or users. Apply only with an accurate account of your own role, the project’s actual status, and AI assistance where relevant. No application or repository has been created by this package.
