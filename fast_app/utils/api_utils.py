from types import UnionType
from typing import Annotated, TypeAliasType, Union, get_args, get_origin

from quart import request


def is_list_type(annotation: object) -> bool:
    """Return True if the annotation represents a (possibly Optional) list type."""
    origin = get_origin(annotation)
    if isinstance(annotation, TypeAliasType):
        return is_list_type(annotation.__value__)
    if isinstance(origin, TypeAliasType):
        return is_list_type(origin.__value__)
    if origin is Annotated:
        return is_list_type(get_args(annotation)[0])
    if origin in (Union, UnionType):
        args = get_args(annotation)
        # Two members including None means T | None. Without the length check,
        # str | list | None would collect all values instead of keeping the first.
        if len(args) == 2 and type(None) in args:
            return any(is_list_type(arg) for arg in args)
        # Preserve how mixed scalar/list unions were parsed on each Python version.
        return origin is Union and any(get_origin(arg) is list for arg in args)
    return annotation is list or origin is list


def collect_list_values(param_name: str) -> list[str]:
    """Collect list-like values from query string for a given name.

    Supports both repeated keys and the common key[] style. Also accepts a
    single CSV value (e.g. "a,b,c").
    """
    # Repeated keys: ?tag=a&tag=b
    values: list[str] = request.args.getlist(param_name)
    # key[] style: ?tag[]=a&tag[]=b
    values += request.args.getlist(f"{param_name}[]")
    if not values:
        return []
    # If any value contains commas, split and flatten
    split_values: list[str] = []
    for raw in values:
        if "," in raw:
            split_values.extend([part.strip() for part in raw.split(",") if part.strip() != ""])
        else:
            split_values.append(raw)
    return split_values