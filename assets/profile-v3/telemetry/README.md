# Profile V3 data

Run `python -B scripts/render_profile_v3.py --check` from the repository root to verify the saved snapshot against all eight generated SVGs without network access. To fetch new public data, run `python -B scripts/render_profile_v3.py`. The collector accepts the optional `GH_TOKEN` environment variable for GitHub REST requests. The contribution-calendar request always uses the signed-out view.

## Language Matrix

The matrix inventories public, non-fork repositories owned by RaizeiID, including this profile repository. Source repositories have positive byte counts in GitHub's Languages endpoint. The bars show the number of source repositories containing each language out of the total source-repository count. Byte shares represent GitHub Linguist's classifications across that same set.

GitHub Linguist filters common vendored, generated, and documentation paths and honors repository overrides. Binary files are outside the language measure. GitHub's classifications depend on each repository's data and configuration. The tracked historical patch and payload copies in Snipping_Box_Translation can contribute to its Linguist byte total. Per-repository language bytes, including which language is largest in each repository, can be read in the saved snapshot. These measurements describe repository contents and don't infer who authored each file or how skilled they are. [Languages API](https://docs.github.com/en/rest/repos/repos#list-repository-languages) · [GitHub Linguist](https://github.com/github-linguist/linguist)

## Signal Telemetry

The chart uses the last 12 seven-day bins from the GitHub contribution calendar as shown to signed-out readers. The annual total counts its visible calendar period. GitHub can include anonymized private activity if that profile setting is enabled. Current streak may end on the previous day if the newest day has no activity yet.

Repository stars are summed over the public non-fork inventory. The saved snapshot contains the source URLs, retrieval date UTC, repository counts by language, and calendar values used to render the charts. [Public profile calendar](https://github.com/RaizeiID#contribution-graph) · [Saved data](public-snapshot.json)

## Updates

The [Profile V3 data workflow](../../../.github/workflows/profile-v3-data.yml) validates pull requests offline. It refreshes on the default branch daily at 04:41 UTC or on manual dispatch. A failed collection, offline check, or rejected non-fast-forward push leaves the previously published assets available. The contribution calendar and SVGs can still be inspected from the repository if the scheduled job is delayed.
