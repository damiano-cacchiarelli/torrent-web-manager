# Testing

[Development guide](README.md) · [CI checks](../../.github/workflows/checks.yml)

## Offline checks

From the repository root, activate the [Python 3.14 environment](../user/getting-started.md#local-python) with `. .venv/bin/activate` in a POSIX shell or `.\.venv\Scripts\Activate.ps1` in PowerShell.

```sh
python -m pip install -r requirements-dev.txt
python -m pip check
python -m unittest discover -s tests -v
```

The suite covers [API, configuration and SQLite](../../tests/test_workflows.py), [console logging](../../tests/test_console_logging.py) and [release logic](../../tests/test_release.py). It uses temporary data and requires no live torrent client.

For documentation changes run the following check from the checkout with Python alone. It verifies relative Markdown links and headings, tracker IDs and dependencies, decision references and the coverage matrix.

```sh
python .github/scripts/check_docs.py
```

Review [documentation impact](documentation.md#local-checks) for code changes. The [review tests](../../tests/test_docs_impact.py) exercise path matching, exceptions and Git comparisons.

## Browser checks

Use the Node.js version from [local setup](../user/getting-started.md#local-python). Build the Vue pages before running the [offline walkthrough](../../tests/browser_workflows.py), including [preferences](../../tests/browser_preferences.py) and [recovery](../../tests/browser_recovery.py).

```sh
npm --prefix src/web-ui ci
npm --prefix src/web-ui run build
python -m playwright install chromium
python tests/browser_workflows.py --offline --browser chromium
```

On Linux, CI uses `python -m playwright install --with-deps chromium` to install system libraries too. For interactive development, start FastAPI on port 8000 and run `npm --prefix src/web-ui run dev` in another terminal. Vite serves <http://127.0.0.1:5173/> by default and forwards `/api` requests to FastAPI. Rebuild to serve your changes from port 8000.

CI also builds a Linux container with a legacy YAML version and checks ping, embedded version and task storage. The image runs as UID 10001. In restrictive checkouts ensure copied application files and the mounted YAML are readable by that UID. Keep credentials in the environment. See the [release guide](releases.md) for publication.

## Functional review

Use an [isolated preview](preview-environments.md) to check a proposed revision before integration. Record the observed results against the issue criteria. During stabilization, run the [regression checklist](releases.md#regression-checklist) against each pinned beta.

## Optional Windows walkthrough

Install Chrome and desktop qBittorrent, then run this command from the activated environment in PowerShell.

```powershell
python tests/browser_workflows.py "C:\Program Files\qBittorrent\qbittorrent.exe"
```

The [walkthrough](../../tests/browser_workflows.py) runs the seven use cases with a temporary [client profile](../../tests/live_profile.py), private synthetic torrents, a local HTTP source, temporary SQLite storage and FastAPI. It includes [controlled recovery tests](../../tests/browser_recovery.py) for short transitions. It closes the test processes afterward. Repeat it when changing client compatibility or file handling. For visual changes also use the [screen checklist](ui-guide.md#review-checklist-for-new-screens).
