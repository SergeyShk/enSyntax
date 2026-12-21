# English dependency parser (enSyntax)
#
# Copyright (C) 2026
# Author: Sergey Shkarin <kouki.sergey@gmail.com>
# URL: <https://github.com/SergeyShk/enSyntax>

from ._ensyntax import Parser, __version__

__description__ = """Fast English dependency parser written in Rust with a Python API.
Requires Python 3.11 or newer"""
__author__ = "Sergey Shkarin"
__author_email__ = "kouki.sergey@gmail.com"

__all__ = ["Parser", "__version__"]
