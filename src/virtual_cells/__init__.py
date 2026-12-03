"""Virtual Cells project: GEARS on unseen perturbations (Norman et al. 2019)."""


def hide_local_paths(repo_dir):
    """Keep this computer's folders out of saved notebook outputs.

    Returns ``short(path) -> str``, which shows the repository as ``<repo>`` and the home
    folder as ``~``, and makes Python warnings print their file paths the same way.
    Called once in the setup cell of every notebook, so outputs stay clean however the
    notebook is run (Jupyter, VS Code, ``make``). ``tests/test_privacy.py`` checks the result.
    """
    import warnings
    from pathlib import Path

    swaps = [(str(Path(repo_dir).resolve()), "<repo>")]
    home = str(Path.home())
    if len(home) > 1:  # never replace "/" itself
        swaps.append((home, "~"))

    def short(text):
        text = str(text)
        for old, new in swaps:
            text = text.replace(old, new)
        return text

    original = getattr(warnings.formatwarning, "_original", warnings.formatwarning)

    def formatwarning(*args, **kwargs):
        return short(original(*args, **kwargs))

    formatwarning._original = original  # rerunning the setup cell does not wrap twice
    warnings.formatwarning = formatwarning
    return short
