"""Stub adapter for open-source-parsers/jsoncpp (C++, CMake, ctest). NOT implemented.

What a working adapter needs:
- env_dockerfile: gcc + cmake image pinned by digest, configure and build at image build time.
- source_dir: src/lib_json and include/json (artifact paths).
- feature tests: a new test executable registered with ctest, or cases appended to
  src/test_lib_json; report via `ctest --output-junit`.
- mutation operators: clang-based source mutation (e.g. mull) instead of Python's ast.
"""


class JsoncppAdapter:
    name = "jsoncpp"

    def __getattr__(self, item):
        raise NotImplementedError(
            "The jsoncpp adapter is a documented stub. Only the click adapter is implemented; "
            "see factory/adapters/jsoncpp_stub.py for what it needs."
        )
