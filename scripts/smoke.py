"""
Check of the installed package before publishing

Run as `python scripts/smoke.py [version]`; from the `scripts` directory the package is the installed
one, not the sources of the repository.
"""

import sys
import sysconfig

import ensyntax

assert "site-packages" in ensyntax.__file__, ensyntax.__file__
# In Python without the GIL importing the module must not enable the GIL again
if sysconfig.get_config_var("Py_GIL_DISABLED"):
    assert not sys._is_gil_enabled()
if len(sys.argv) > 1:
    assert ensyntax.__version__ == sys.argv[1], (ensyntax.__version__, sys.argv[1])
print(f"ensyntax {ensyntax.__version__}")
