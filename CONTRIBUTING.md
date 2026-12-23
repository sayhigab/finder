# Contributing

Finder is an early research project. Small, reproducible changes are welcome.

1. Fork the repository and create a branch.
2. Install with `python -m pip install -e ".[demo]"`.
3. Run `python -m unittest discover -s tests -v`.
4. Explain the problem, the change and the verification in your pull request.

Please include a test for behavioral changes. Do not commit private datasets, credentials, model weights without permission, exact sensitive locations, or generated runs. Report results with dataset attribution, sample counts and limitations. Do not claim scientific validation from synthetic data alone.

## Community conduct

Be respectful, constructive and transparent about evidence. Harassment, discrimination and personal attacks are not acceptable. Report problems to maintainers through GitHub's appropriate reporting channels.

## README translations

English (`README.md`) is the canonical source. Update the nine translated READMEs when substantive features, metrics, caveats or instructions change. Keep the language navigation, relative links and executable examples synchronized; the documentation tests check links and code blocks, but not linguistic accuracy. The synthetic benchmark and its graphic have locale-specific versions; deeper methodology and study documents are currently in English.
