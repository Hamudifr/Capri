"""Tests for capri_runtime.mcp_dependency_review (S348)."""
import pytest

from capri_runtime.mcp_dependency_review import (
    DependencyError,
    classify_selector,
    extract_package,
    review_command,
    review_servers,
    SAFE,
    HIGH,
    MEDIUM,
    REVIEW,
)


# --- classify_selector: npm ----------------------------------------

def test_npm_exact():
    assert classify_selector("package@1.2.3") == SAFE


def test_npm_bare():
    assert classify_selector("package") == HIGH


def test_npm_scoped_bare():
    assert classify_selector("@scope/package") == HIGH


def test_npm_dist_tags():
    assert classify_selector("package@latest") == HIGH
    assert classify_selector("package@beta") == HIGH
    assert classify_selector("package@next") == HIGH


def test_npm_ranges():
    assert classify_selector("package@^1.2.0") == MEDIUM
    assert classify_selector("package@~1.2.0") == MEDIUM
    assert classify_selector("package@1.x") == MEDIUM
    assert classify_selector("package@*") == MEDIUM


def test_npm_scoped_exact():
    assert classify_selector("@scope/package@1.2.3") == SAFE
    assert classify_selector("@scope/package@latest") == HIGH


# --- classify_selector: docker ------------------------------------

def test_docker_digest_safe():
    assert classify_selector("example/server@sha256:" + "a" * 64) == SAFE


def test_docker_tag_high():
    assert classify_selector("example/server:1.2.3") == HIGH
    assert classify_selector("example/server") == HIGH
    assert classify_selector("example/server:latest") == HIGH


# --- classify_selector: python -------------------------------------

def test_python_exact():
    assert classify_selector("package==1.2.3") == SAFE
    assert classify_selector("package==1.2") == SAFE


def test_python_bare():
    assert classify_selector("package") == HIGH


def test_python_ranges():
    assert classify_selector("package>=1.2,<2") == MEDIUM
    assert classify_selector("package~=1.2") == MEDIUM
    assert classify_selector("package==1.*") == MEDIUM
    assert classify_selector("package!=1.0.0") == MEDIUM


# --- classify_selector: review ------------------------------------

def test_review_paths_and_urls():
    assert classify_selector("./local/script.sh") == REVIEW
    assert classify_selector("/usr/local/bin/foo") == REVIEW
    assert classify_selector("git+https://example.com/repo") == REVIEW
    assert classify_selector("https://example.com/pkg") == REVIEW


def test_review_empty():
    assert classify_selector("") == REVIEW


def test_classify_non_string():
    with pytest.raises(DependencyError):
        classify_selector(123)


# --- extract_package -----------------------------------------------

def test_extract_npx():
    assert extract_package("npx some-pkg@1.2.3") == "some-pkg@1.2.3"


def test_extract_npm_exec():
    assert extract_package("npm exec some-pkg") == "some-pkg"


def test_extract_bunx_and_bun_x():
    assert extract_package("bunx foo@^1.0.0") == "foo@^1.0.0"
    assert extract_package("bun x foo") == "foo"


def test_extract_pnpm_yarn():
    assert extract_package("pnpm dlx bar") == "bar"
    assert extract_package("yarn dlx baz") == "baz"


def test_extract_uvx_uv_tool():
    assert extract_package("uvx tool@1.2.3 cmd") == "tool@1.2.3"
    assert extract_package("uv tool run tool@1.2.3 cmd") == "tool@1.2.3"


def test_extract_pipx():
    assert extract_package("pipx run tool") == "tool"


def test_extract_package_flag():
    assert extract_package("npx --package ecc-universal ecc") == "ecc-universal"
    assert extract_package("npx -p pkg@1.0.0 run") == "pkg@1.0.0"


def test_extract_from_spec_flags():
    assert extract_package("uvx --from tool==1.2.3 tool-cmd") == "tool==1.2.3"
    assert extract_package("uvx --from=tool==1.2.3 tool-cmd") == "tool==1.2.3"
    assert extract_package("pipx run --spec tool==1.2.3 tool-cmd") == "tool==1.2.3"


def test_extract_docker():
    assert extract_package("docker run --rm -i example/server:1.2.3 serve") == "example/server:1.2.3"
    assert extract_package("docker run example/server serve") == "example/server"
    assert extract_package("docker container run alpine") == "alpine"


def test_extract_docker_value_flag():
    assert extract_package("docker run --name myimg example/server") == "example/server"


def test_extract_non_runner():
    assert extract_package("python script.py") is None
    assert extract_package("") is None


# --- review findings -----------------------------------------------

def test_review_command_high():
    f = review_command("npx mutable-pkg@latest", "web", ".mcp.json")
    assert f.server == "web"
    assert f.package == "mutable-pkg@latest"
    assert f.result == HIGH
    assert f.config == ".mcp.json"


def test_review_command_safe():
    f = review_command("docker run img@sha256:" + "b" * 64, "svc")
    assert f.result == SAFE


def test_review_command_not_runner():
    f = review_command("python x.py", "svc")
    assert f.result == REVIEW
    assert f.package is None


def test_review_servers():
    servers = [
        {"name": "a", "command": "npx pkg@1.2.3"},
        {"name": "b", "command": "npx pkg@latest"},
    ]
    findings = review_servers(servers, ".mcp.json")
    assert [x.result for x in findings] == [SAFE, HIGH]
    assert findings[0].config == ".mcp.json"
    assert findings[1].package == "pkg@latest"
