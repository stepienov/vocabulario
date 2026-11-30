"""Wczytywanie manifestów LSP z katalogów językowych."""

from __future__ import annotations

from pathlib import Path

import yaml

from app.lsp.models import LanguageManifest

_LSP_ROOT = Path(__file__).resolve().parent


class _UniqueKeyLoader(yaml.SafeLoader):
    pass


def _construct_unique_mapping(loader: _UniqueKeyLoader, node, deep=False):
    mapping = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=deep)
        try:
            duplicate = key in mapping
        except TypeError as exc:
            raise yaml.YAMLError(f"unhashable mapping key at line {key_node.start_mark.line + 1}") from exc
        if duplicate:
            raise yaml.YAMLError(
                f"duplicate mapping key {key!r} at line {key_node.start_mark.line + 1}"
            )
        mapping[key] = loader.construct_object(value_node, deep=deep)
    return mapping


_UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_unique_mapping
)


def lsp_root() -> Path:
    return _LSP_ROOT


def manifest_path(code: str) -> Path:
    return _LSP_ROOT / code.lower().strip() / "manifest.yaml"


def parse_manifest_yaml(source: str) -> dict:
    """Parse a manifest while rejecting duplicate keys at every nesting level."""
    raw = yaml.load(source, Loader=_UniqueKeyLoader)
    if not isinstance(raw, dict):
        raise TypeError("Niepoprawny manifest LSP: oczekiwano mapy na najwyższym poziomie")
    return raw


def load_manifest(code: str) -> LanguageManifest:
    path = manifest_path(code)
    if not path.is_file():
        raise FileNotFoundError(f"Brak manifestu LSP dla '{code}': {path}")
    try:
        raw = parse_manifest_yaml(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ValueError(f"Niepoprawny YAML manifestu LSP {path}: {exc}") from exc
    return LanguageManifest.model_validate(raw)
