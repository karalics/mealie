#!/usr/bin/env python3
"""Generate LikeC4 code-level .c4 files from grimp.dot.

Run from repo root:
    python3 docs/architecture/_generate_code_views.py

Reads: docs/architecture/grimp.dot
Writes: docs/architecture/code_<pkg>.c4 (one per top-level mealie.* package)
"""

import re
import os
from collections import defaultdict

BASE_DIR = os.path.join(os.path.dirname(__file__))
GRIMP_DOT = os.path.join(BASE_DIR, "grimp.dot")

# ── Parse grimp.dot ─────────────────────────────────────────────

edges = []
with open(GRIMP_DOT) as f:
    for line in f:
        m = re.match(r'\s*"([^"]+)"\s*->\s*"([^"]+)"', line)
        if m:
            edges.append((m.group(1), m.group(2)))


def get_package(mod: str) -> str:
    parts = mod.split(".")
    return ".".join(parts[:2]) if len(parts) >= 2 else mod


# Map package name → component identifier in the model
PKG_TO_COMPONENT = {
    "mealie.routes": "routes",
    "mealie.services": "services",
    "mealie.repos": "repos",
    "mealie.schema": "schema",
    "mealie.db": "db",
    "mealie.core": "core",
    "mealie.pkgs": "pkgs",
    "mealie.lang": "lang",
    "mealie.middleware": "middleware",
    "mealie.app": "app-mod",
    "mealie.main": "main-mod",
    "mealie.assets": "assets",
}

# Short human-readable labels for modules
COMPONENT_LABELS = {
    "mealie.routes": "routes",
    "mealie.services": "services",
    "mealie.repos": "repos",
    "mealie.schema": "schema",
    "mealie.db": "db",
    "mealie.core": "core",
    "mealie.pkgs": "pkgs",
    "mealie.lang": "lang",
    "mealie.middleware": "middleware",
    "mealie.app": "app",
    "mealie.main": "main",
    "mealie.assets": "assets",
}


def module_to_id(module_path: str, package: str) -> str:
    """Convert a Python module path to a LikeC4 identifier within its component."""
    if module_path == package:
        return "_init"
    prefix = package + "."
    if not module_path.startswith(prefix):
        raise ValueError(f"{module_path} not in {package}")
    remaining = module_path[len(prefix) :]
    # Replace dots with hyphens for flat hierarchy
    return remaining.replace(".", "-")


def module_to_fqn(module_path: str, package: str) -> str:
    """Get the full FQN of a module element in the LikeC4 model."""
    comp = PKG_TO_COMPONENT[package]
    mid = module_to_id(module_path, package)
    return f"mealie.backend.{comp}.{mid}"


def module_label(module_path: str, package: str) -> str:
    """Human-readable label for a module element."""
    if module_path == package:
        return "__init__"
    prefix = package + "."
    return module_path[len(prefix) :]


def get_subpackage(module_path: str, package: str) -> str:
    """Get subpackage name, or 'root' if directly under package."""
    if module_path == package:
        return "root"
    prefix = package + "."
    remaining = module_path[len(prefix) :]
    parts = remaining.split(".")
    return parts[0] if len(parts) > 1 else "root"


# ── Collect data per package ────────────────────────────────────

packages_to_generate = [
    pkg for pkg in PKG_TO_COMPONENT if pkg not in ("mealie",)
]

for pkg in packages_to_generate:
    comp_id = PKG_TO_COMPONENT[pkg]
    comp_label = COMPONENT_LABELS[pkg]

    # Modules in this package
    modules = set()
    for src, dst in edges:
        if get_package(src) == pkg:
            modules.add(src)
        if get_package(dst) == pkg:
            modules.add(dst)
    modules = sorted(modules)

    if not modules:
        continue

    # Internal edges (both endpoints in package)
    internal_edges = [
        (s, d) for s, d in edges if get_package(s) == pkg and get_package(d) == pkg
    ]

    # Outbound: module in this pkg → module in another pkg
    # Collapse to (source_module, target_package) pairs
    outbound = set()
    for s, d in edges:
        if get_package(s) == pkg and get_package(d) != pkg and d.startswith("mealie."):
            target_pkg = get_package(d)
            if target_pkg in PKG_TO_COMPONENT:
                outbound.add((s, target_pkg))
    outbound = sorted(outbound)

    # Inbound: module in another pkg → module in this pkg
    # Collapse to (source_package, target_module) pairs
    inbound = set()
    for s, d in edges:
        if get_package(d) == pkg and get_package(s) != pkg and s.startswith("mealie."):
            source_pkg = get_package(s)
            if source_pkg in PKG_TO_COMPONENT:
                inbound.add((source_pkg, d))
    inbound = sorted(inbound)

    # Group modules by subpackage
    subpkg_groups = defaultdict(list)
    for mod in modules:
        sp = get_subpackage(mod, pkg)
        subpkg_groups[sp].append(mod)

    # ── Generate .c4 file ───────────────────────────────────────
    lines = []
    lines.append(f"// Code-level view for {pkg}")
    lines.append(f"// Generated from grimp.dot — do not edit manually")
    lines.append("")

    # Model: extend the component with module elements
    lines.append("model {")
    lines.append(f"  extend mealie.backend.{comp_id} {{")
    for mod in modules:
        mid = module_to_id(mod, pkg)
        mlabel = module_label(mod, pkg)
        lines.append(f'    {mid} = module "{mlabel}"')
    lines.append("  }")
    lines.append("")

    # Internal relationships
    if internal_edges:
        lines.append(f"  // Internal imports within {pkg}")
        for src, dst in sorted(internal_edges):
            src_fqn = module_to_fqn(src, pkg)
            dst_fqn = module_to_fqn(dst, pkg)
            lines.append(f"  {src_fqn} -[imports]-> {dst_fqn}")

    # Outbound boundary relationships
    if outbound:
        lines.append("")
        lines.append(f"  // Outbound imports from {pkg} to other packages")
        # Deduplicate: one relationship per (source_module_fqn, target_component_fqn)
        seen = set()
        for src_mod, target_pkg in outbound:
            src_fqn = module_to_fqn(src_mod, pkg)
            target_comp = PKG_TO_COMPONENT[target_pkg]
            target_fqn = f"mealie.backend.{target_comp}"
            key = (src_fqn, target_fqn)
            if key not in seen:
                seen.add(key)
                lines.append(f"  {src_fqn} -> {target_fqn}")

    # Inbound boundary relationships
    if inbound:
        lines.append("")
        lines.append(f"  // Inbound imports from other packages into {pkg}")
        seen = set()
        for source_pkg, target_mod in inbound:
            source_comp = PKG_TO_COMPONENT[source_pkg]
            source_fqn = f"mealie.backend.{source_comp}"
            target_fqn = module_to_fqn(target_mod, pkg)
            key = (source_fqn, target_fqn)
            if key not in seen:
                seen.add(key)
                lines.append(f"  {source_fqn} -> {target_fqn}")

    lines.append("}")
    lines.append("")

    # View
    lines.append("views {")
    view_id = f"code-{comp_label.replace('_', '-')}"
    lines.append(f"  view {view_id} of mealie.backend.{comp_id} {{")
    lines.append(f'    title "Code — {pkg}"')
    lines.append(
        f'    description "Module-level imports within {pkg} (from grimp.dot)"'
    )
    lines.append("")

    # Groups by subpackage
    sorted_subpkgs = sorted(subpkg_groups.keys())
    for sp in sorted_subpkgs:
        sp_modules = subpkg_groups[sp]
        group_label = sp if sp != "root" else f"{comp_label} (root)"
        lines.append(f'    group "{group_label}" {{')
        fqns = [module_to_fqn(m, pkg) for m in sp_modules]
        lines.append(f"      include {', '.join(fqns)}")
        lines.append("    }")

    # Include all internal relationships
    lines.append("")
    lines.append(
        f"    include mealie.backend.{comp_id}.* -> mealie.backend.{comp_id}.*"
    )

    # Include boundary edges (show neighboring components)
    boundary_pkgs = set()
    for _, target_pkg in outbound:
        boundary_pkgs.add(target_pkg)
    for source_pkg, _ in inbound:
        boundary_pkgs.add(source_pkg)

    if boundary_pkgs:
        boundary_fqns = sorted(
            f"mealie.backend.{PKG_TO_COMPONENT[p]}" for p in boundary_pkgs
        )
        lines.append("")
        lines.append(f"    // Boundary components")
        lines.append(f"    include {', '.join(boundary_fqns)}")
        lines.append(
            f"    include mealie.backend.{comp_id}.* -> mealie.backend.*"
        )
        lines.append(
            f"    include mealie.backend.* -> mealie.backend.{comp_id}.*"
        )

    lines.append("")
    lines.append("    autoLayout TopBottom")
    lines.append("  }")
    lines.append("}")
    lines.append("")

    # Write file
    out_path = os.path.join(BASE_DIR, f"code_{comp_label}.c4")
    with open(out_path, "w") as f:
        f.write("\n".join(lines))
    print(f"  wrote {out_path} ({len(modules)} modules, {len(internal_edges)} internal edges)")

print("Done.")
