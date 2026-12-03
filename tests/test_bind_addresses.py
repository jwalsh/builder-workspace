"""Servers in this repo bind to localhost unless told otherwise.

These tests read the source; they never import or start a server, so they
can't open a port. A server reached through 127.0.0.1 would answer on a
wide bind too, so connecting to one couldn't catch this.
"""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCALHOST = "127.0.0.1"


def calls(path, name):
    tree = ast.parse((ROOT / path).read_text())
    found = [node for node in ast.walk(tree)
             if isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", None)) == name]
    assert found, f"no {name}() call in {path}"
    return found


def keyword(call, name):
    for item in call.keywords:
        if item.arg == name:
            return item.value
    raise AssertionError(f"{ast.unparse(call)} doesn't pass {name}=")


def default_of(value):
    """The literal itself, or the default of os.environ.get(NAME, DEFAULT)."""
    if isinstance(value, ast.Constant):
        return value.value
    if isinstance(value, ast.Call) and ast.unparse(value.func) == "os.environ.get" and len(value.args) == 2:
        assert value.args[0].value != "HOST", "zsh sets HOST; use a variable of your own"
        return default_of(value.args[1])
    raise AssertionError(f"can't tell the default of {ast.unparse(value)}")


def test_skill_tree_explorer_binds_localhost_without_debugger():
    for call in calls("projects/SkillTreeExplorer/main.py", "run"):
        assert default_of(keyword(call, "host")) == LOCALHOST
        debug = keyword(call, "debug")
        assert not (isinstance(debug, ast.Constant) and debug.value), "debugger must be opt-in"


def test_metrics_simulator_passes_a_localhost_address():
    path = "scripts/metrics_simulator.py"
    for call in calls(path, "start_http_server"):
        keyword(call, "addr")
    source = (ROOT / path).read_text()
    assert re.search(r'host: str = "127\.0\.0\.1"', source)
    assert re.search(r'"--host", default="127\.0\.0\.1"', source)


def test_compose_ports_publish_on_localhost_only():
    for path in ["projects/SmartContractAnalyzer/docker-compose.yml", "projects/SmartContractAnalyzer/_.sh"]:
        mappings = re.findall(r'^\s*- \\?"([^"\\]+)\\?"\s*$', (ROOT / path).read_text(), re.M)
        ports = [m for m in mappings if re.fullmatch(r"[\d.:]+", m)]
        assert len(ports) == 9, f"{path}: expected 9 port mappings, found {ports}"
        wide = [m for m in ports if not m.startswith(LOCALHOST + ":")]
        assert not wide, f"{path} publishes on every interface: {wide}"


def test_examples_people_copy_bind_localhost():
    assert "host='0.0.0.0'" not in (ROOT / "docs/implementation-targets.md").read_text()
    assert "start_http_server(8000)" not in (ROOT / "rfcs/rfc-003-monitoring.md").read_text()
