"""A config read on one thread while another thread is still importing ``agent.secret_scope``.

``sys.modules`` lists a module before its body ran. The read took that half-made module and raised
``AttributeError: partially initialized module 'agent.secret_scope' ... has no attribute 'override_scope_read'``.
Run in a fresh interpreter: the race is over the process's first import of the module.
"""

import subprocess
import sys

import pytest

_RACE = '''
import importlib.util, sys, threading
from pathlib import Path

from hermes_cli import config, config_env_refs

NAME = "agent.secret_scope"
assert NAME not in sys.modules, "a config import must not load it"
entered, release = threading.Event(), threading.Event()


class HeldImport:
    """Imports the real module, pausing before its body runs."""

    def find_spec(self, name, path=None, target=None):
        if name != NAME:
            return None
        sys.meta_path.remove(self)
        spec = importlib.util.find_spec(name)
        run_body = spec.loader.exec_module

        def exec_module(module):
            entered.set()
            assert release.wait(20)
            run_body(module)

        spec.loader.exec_module = exec_module
        return spec


def read():
    try:
        got.append(READ())
    except BaseException as exc:
        got.append(repr(exc))


READ = {
    "load_config": lambda: config.load_config()["model"]["default"],
    "env_ref": lambda: config_env_refs._env_ref_lookup("RACE_VALUE"),
}[sys.argv[1]]
got = []
sys.meta_path.insert(0, HeldImport())
importer = threading.Thread(target=importlib.import_module, args=(NAME,))
importer.start()
assert entered.wait(20)
reader = threading.Thread(target=read)
reader.start()
reader.join(0.5)
early = list(got)
release.set()
importer.join(20)
reader.join(20)
print("early", early)
print("got", got)
'''


@pytest.mark.parametrize("read", ["load_config", "env_ref"])
def test_the_read_waits_for_the_import_and_gets_its_value(tmp_path, monkeypatch, read):
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    monkeypatch.setenv("RACE_VALUE", "from-env")
    (tmp_path / "config.yaml").write_text("model:\n  default: ${RACE_VALUE}\n", encoding="utf-8")

    done = subprocess.run([sys.executable, "-c", _RACE, read], capture_output=True, text=True, timeout=60,
                          stdin=subprocess.DEVNULL, check=False)

    assert done.returncode == 0, done.stderr
    assert done.stdout.splitlines()[-2:] == ["early []", "got ['from-env']"]
