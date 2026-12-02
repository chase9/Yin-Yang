"""Run the tests against a temporary home directory.

yin_yang works out the config file path and the systemd unit paths when it is
imported, so the environment has to be changed here, before any test module
imports it. Without this, tests overwrite the user's own config and systemd
timer files.
"""

import os
import shutil
import tempfile

_test_home = tempfile.mkdtemp(prefix='yin_yang-tests-')
os.environ['HOME'] = _test_home
os.environ['XDG_CONFIG_HOME'] = os.path.join(_test_home, '.config')
os.environ['XDG_DATA_HOME'] = os.path.join(_test_home, '.local', 'share')
# a real home has these, and the app expects them to exist
os.makedirs(os.environ['XDG_CONFIG_HOME'])
os.makedirs(os.environ['XDG_DATA_HOME'])


def pytest_unconfigure(config):
    shutil.rmtree(_test_home, ignore_errors=True)
