# Working on the website with Claude Code

Setup notes and first steps. Updates are a conversation in the Claude desktop app's **Code** tab.

## 1. Install three programs (Windows)
1. **GitHub Desktop**: https://desktop.github.com. Sign in as **martinabel81**. It handles your GitHub login and shows every change visually.
2. **Git for Windows**: https://git-scm.com/downloads/win. Accept the defaults. Claude Code uses it to run commands and publish.
3. **Python**: https://www.python.org/downloads/. **Tick "Add python.exe to PATH"** on the first installer screen.

## 2. Local copy: done
The website is cloned at `C:\Users\m.abel\GitHub\website`, next to your research projects. This folder is now the
**only** place to edit the site; the old Dropbox "Martin Website" folder is retired.

## 3. Publishing
`python tools/build.py` → commit → `git push`. The first push opens a browser window once to sign in to GitHub.

## 4. Open the project in Claude Code
1. Open the Claude desktop app → **Code** tab (top centre).
2. Choose **Local** → **Select folder** → `C:\Users\m.abel\GitHub\website`.
3. Set the permission mode (next to the send button) to **Manual** at first, so Claude asks before each change or command.

## 5. First prompts to try (in this order)
1. `Read CLAUDE.md and README.md and explain how this project is organised.`
2. `Install the Python requirements in tools/requirements.txt, then run tools/build.py and show me git status.`
3. `Commit everything with a clear message and push it to GitHub.` → GitHub may open a browser window once to sign in.
   Then check martinabel.net after a minute.
4. `Run tools/find_papers.py and tell me which papers are missing from the site.`
5. `Download the newest one, extract its figures, show me the candidates and suggest a key figure and a one-sentence key finding.`

## Good habits
- Ask Claude to **explain before doing** anything you don't understand ("what will this command do?").
- Look at the **diff** (the `+12 -3` indicator) before accepting edits.
- Commit small steps. Every commit can be undone, in GitHub Desktop's **History** tab.
- You approve every key finding and figure. Claude must not invent numbers.
