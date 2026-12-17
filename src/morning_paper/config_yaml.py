"""Strict YAML loading for application configuration."""

import yaml


class DuplicateKeyError(ValueError):
    """Raised when a YAML mapping contains duplicate keys."""


class StrictSafeLoader(yaml.SafeLoader):
    """Safe YAML loader that rejects duplicate mapping keys."""


def construct_unique_mapping(loader, node):
    loader.flatten_mapping(node)

    mapping = {}

    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)

        if key in mapping:
            line = key_node.start_mark.line + 1

            raise DuplicateKeyError(
                f"Duplicate YAML key {key!r} at line {line}"
            )

        mapping[key] = loader.construct_object(value_node)

    return mapping


StrictSafeLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    construct_unique_mapping,
)


def load_yaml(path):
    """Read a YAML document without accepting duplicate keys."""

    with open(path, encoding="utf-8") as file:
        return yaml.load(file, Loader=StrictSafeLoader)
