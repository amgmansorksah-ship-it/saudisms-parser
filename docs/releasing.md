# Release checklist

1. From a clean checkout, compare the version in **pyproject.toml** with [CHANGELOG.md](../CHANGELOG.md) and the intended Git tag. Review tracked files and the release notes for real SMS or identifiers.
2. Run **python -m unittest discover -s tests -v** in the project environment. Install **build** and **twine** into that environment. Build and check the two fresh distributions using the commands below.
3. After owner approval, push the reviewed source and tag **v0.1.0** to the public repository. Wait for the GitHub Actions checks on the tag to pass.
4. Create a GitHub release draft titled **SaudiSMS Parser 0.1.0 preview**. Use the 0.1.0 changelog entry as its notes and attach the verified wheel and source archive. Mark the release as a pre-release and publish it. [GitHub release documentation](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)
5. Confirm the repository, release notes, test status, and downloadable assets from the public page.

## Build and verify distributions

    python -m build
    python -m twine check --strict dist/saudisms_parser-0.1.0.tar.gz dist/saudisms_parser-0.1.0-py3-none-any.whl

## First users and contributors

- Demo the synthetic SmartBudget import to KFUPM computing peers. Ask a few volunteers to run it locally and report which fields or steps caused trouble, using synthetic reproductions.
- After launch, share a short Arabic walkthrough and the GitHub link with a Saudi Python or fintech developer community that allows project announcements. Show a working example and invite feedback on one specific format.
- Post small, testable issues such as adding Arabic aliases or a synthetic date edge case. Describe the expected result and link to the contribution guide. Invite volunteers to verify Alinma and Al Rajhi formats locally before widening the pilot.
