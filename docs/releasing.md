# Making a release

1. Raise the version in `ramrent/__init__.py` and `package.json`, and add it to `CHANGELOG.md`.
2. `python3 scripts/build_release.py --write` builds `dist/ram-rent-VERSION.tar` and puts the checksum into `install.sh`.
3. `/usr/bin/python3 -m unittest` must pass.
4. Commit, push, and wait for the tests on GitHub.
5. `gh release create vVERSION dist/ram-rent-VERSION.tar --title "ram-rent VERSION" --notes-file NOTES.md`
6. In an empty folder: `npx github:vanthienha199/ram-rent`, then the installer from the README, then `ram-rent uninstall`.
7. Only if the package is on npm too: `npm publish`. After that the short form `npx ram-rent` works.

The installer fetches the archive from the release, so step 5 must be done before anybody uses it.

The web page is `docs/index.html`. GitHub Pages can serve it from the main branch, folder `/docs`.
