"""Prepare Circom sources for the bundled, version-2.1.8 AST builder."""

import os
import re
from pathlib import Path

from Model.Config import compare_versions


AST_BUILDER_VERSION = "2.1.8"
_PRAGMA = re.compile(
    r"(?m)^(?P<prefix>\s*pragma\s+circom\s+)"
    r"(?P<version>\d+(?:\.\d+){1,2})(?P<suffix>\s*;)"
)
_INCLUDE = re.compile(
    r'(?m)^(?P<prefix>\s*include\s+")(?P<path>[^"\r\n]+)(?P<suffix>"\s*;)'
)


def prepare_ast_source(source_path, output_dir):
    """Create an include-complete shadow tree accepted by the bundled AST builder.

    The selected Circom compiler still receives the original source. Only the AST
    builder sees these copies, whose version pragmas are capped at its own version.
    Relative include layout is mirrored so source offsets retain their compiler meaning.
    """

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    source_path = Path(source_path).resolve()
    sources = {}
    symlink_aliases = {}
    rewritten_versions = {}

    def collect(path):
        path = Path(os.path.abspath(path))
        for parent in (path, *path.parents):
            if parent.is_symlink():
                symlink_aliases[parent] = parent.resolve()
        path = path.resolve()
        if path in sources:
            return
        text = path.read_text(encoding="utf-8")
        sources[path] = text
        for match in _INCLUDE.finditer(text):
            include_path = Path(match.group("path"))
            if not include_path.is_absolute():
                include_path = path.parent / include_path
            if include_path.is_file():
                collect(include_path)

    collect(source_path)

    template_sources = {}
    template_pattern = re.compile(r"\btemplate\s+([A-Za-z_$][A-Za-z0-9_$]*)\s*\(")
    for path, text in sources.items():
        for match in template_pattern.finditer(text):
            template_sources[match.group(1)] = text

    incompatible_versions = {
        path: match.group("version")
        for path, text in sources.items()
        for match in _PRAGMA.finditer(text)
        if compare_versions(match.group("version"), AST_BUILDER_VERSION) > 0
    }
    if not incompatible_versions:


        return source_path, rewritten_versions, template_sources

    common_root = Path(os.path.commonpath([str(path.parent) for path in sources]))
    destinations = {
        path: output_dir / "tree" / path.relative_to(common_root) for path in sources
    }

    for path, original_text in sources.items():
        destination = destinations[path]
        destination.parent.mkdir(parents=True, exist_ok=True)
        text = original_text

        def rewrite_include(match):
            include_path = Path(match.group("path"))
            if not include_path.is_absolute():


                return match.group(0)
            include_path = include_path.resolve()
            if include_path not in destinations:
                return match.group(0)
            shadow_include = destinations[include_path]
            return f'{match.group("prefix")}{shadow_include.as_posix()}{match.group("suffix")}'

        text = _INCLUDE.sub(rewrite_include, text)

        def rewrite_pragma(match):
            version = match.group("version")
            if compare_versions(version, AST_BUILDER_VERSION) <= 0:
                return match.group(0)
            rewritten_versions[path] = version
            return f'{match.group("prefix")}{AST_BUILDER_VERSION}{match.group("suffix")}'

        text = _PRAGMA.sub(rewrite_pragma, text)
        destination.write_text(text, encoding="utf-8")

    for alias, target in sorted(symlink_aliases.items(), key=lambda item: len(item[0].parts)):
        try:
            alias_destination = output_dir / "tree" / alias.relative_to(common_root)
            target_destination = output_dir / "tree" / target.relative_to(common_root)
        except ValueError:
            continue
        if alias_destination.exists() or alias_destination.is_symlink():
            continue
        alias_destination.parent.mkdir(parents=True, exist_ok=True)
        relative_target = os.path.relpath(target_destination, alias_destination.parent)
        alias_destination.symlink_to(relative_target, target_is_directory=target.is_dir())

    return destinations[source_path], rewritten_versions, template_sources
