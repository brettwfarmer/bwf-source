# Test site

Runs the release build of this theme in a private Ghost at http://localhost:2368, with your real content, and checks it.

```bash
./start.sh ~/Downloads/<ghost export>.json   # build, install, import, check
./stop.sh                                    # stop it
```

- **Needs:** Node 22.24+, Python 3, git, zip. On a Mac, Xcode command line tools if the database driver has to be compiled.
- **The export** comes from Ghost Admin (import/export under Settings; confirm the name on screen). It contains drafts and staff email addresses, so keep it out of this repository.
- **Launch files:** the release zip and `site-header-styles.html` (the styles with working notes removed, because page source is public) are written to `~/bwf-test-site`.
- **Wording comes from the export.** The live site is the correct version of all wording, so export first and test second. `approved-copy.json` is the record of the text loaded at the 2026-12-29 launch. It is no longer loaded by default, because it would hide newer edits. For an export made before the launch, run `BWF_LAUNCH_COPY=1 ./start.sh <export>`.
- **It uses the last commit,** not unsaved work.
- **It cannot change the live site.** The scripts only talk to localhost. Images load from the live site, because exports do not include them.
- **Not covered:** real signup email, payments, and the live account's own settings.
- **Every run starts over.** Edits made inside the test site's admin are discarded.

Admin login for the test site is in `api.py`.
