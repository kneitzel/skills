# Contributing

Run the following from the repository root with Python 3.11 or newer.

    python -m unittest discover -s tests/documentation -v

Use temporary Git checkouts with invented commits and synthetic data. Keep
user files, private links, local paths and run evidence out of the repository.
Check the rights and notices of every imported file. Preserve the MIT notice.

Only the contents of `plugins/documentation` will be installed. Keep runtime
references within it. Treat the installation as read-only. Add a black-box
test for each behavior, including the failure a user would otherwise miss.
Update both client manifests and the plugin changelog together.

## Platform checks

Run `python tests/documentation/run.py core` with Python 3.11+, Git and
Pandoc 3. Run `python -I tests/documentation/isolated.py` to exercise a
read-only installation. The separate `python tests/documentation/run.py java`
job requires the [Java prerequisites](plugins/documentation/references/java.md).
The runner reports skipped checks separately and fails on an incomplete set.

For Konrad's own project work, standing permission dated 2026-12-21 covers
Windows checks and retries on the private Windows CI repository designated
in his workspace. Verify the destination is private before each transfer.
Use a fresh test branch and only the required reviewed snapshot with synthetic
inputs. Keep user data, credentials and development history out. Record the
tested revision and run in the ticket. This grants no release permission.
