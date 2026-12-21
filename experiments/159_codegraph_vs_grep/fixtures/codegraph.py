#!/usr/bin/env python3
"""Lightweight code-graph CLI: query functions, callers, callees, and mapped tests."""
import ast
import json
import os
import sys
from collections import defaultdict

def build_graph(root_dir: str) -> dict:
    graph = {
        "functions": {},
        "classes": {},
        "calls": defaultdict(set),
        "callers": defaultdict(set),
        "imports": defaultdict(set),
        "test_map": {},
    }
    
    py_files = []
    for dirpath, _, filenames in os.walk(root_dir):
        for f in filenames:
            if f.endswith(".py"):
                py_files.append(os.path.join(dirpath, f))
    
    for filepath in py_files:
        rel = os.path.relpath(filepath, root_dir)
        try:
            with open(filepath) as fh:
                tree = ast.parse(fh.read(), filename=filepath)
        except SyntaxError:
            continue
        
        module = rel.replace("/", ".").replace(".py", "")
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                fqn = f"{module}.{node.name}"
                graph["functions"][fqn] = {
                    "file": rel,
                    "line": node.lineno,
                    "args": [a.arg for a in node.args.args],
                }
                for child in ast.walk(node):
                    if isinstance(child, ast.Call):
                        callee = None
                        if isinstance(child.func, ast.Name):
                            callee = child.func.id
                        elif isinstance(child.func, ast.Attribute):
                            callee = child.func.attr
                        if callee:
                            graph["calls"][fqn].add(callee)
                            graph["callers"][callee].add(fqn)
            
            elif isinstance(node, ast.ClassDef):
                fqn = f"{module}.{node.name}"
                methods = [n.name for n in node.body if isinstance(n, ast.FunctionDef)]
                graph["classes"][fqn] = {
                    "file": rel,
                    "line": node.lineno,
                    "methods": methods,
                }
    
    for fqn in list(graph["functions"]):
        if fqn.startswith("tests."):
            tested = fqn.replace("tests.test_", "").split(".")[0]
            if tested not in graph["test_map"]:
                graph["test_map"][tested] = []
            graph["test_map"][tested].append(fqn)
    
    for k in graph["calls"]:
        graph["calls"][k] = sorted(graph["calls"][k])
    for k in graph["callers"]:
        graph["callers"][k] = sorted(graph["callers"][k])
    
    return graph

def query_function(graph: dict, name: str) -> dict:
    results = {}
    for fqn, info in graph["functions"].items():
        if name in fqn:
            results[fqn] = {
                **info,
                "calls": graph["calls"].get(fqn, []),
                "called_by": graph["callers"].get(fqn.split(".")[-1], []),
            }
    return results

def query_callers(graph: dict, name: str) -> list:
    return graph["callers"].get(name, [])

def query_tests(graph: dict, module: str) -> list:
    return graph["test_map"].get(module, [])

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: codegraph.py <command> [args]")
        print("Commands: build, query <name>, callers <name>, tests <module>, summary")
        sys.exit(1)
    
    cmd = sys.argv[1]
    root = os.path.dirname(os.path.abspath(__file__))
    graph = build_graph(root)
    
    if cmd == "build":
        output = {
            "functions": graph["functions"],
            "classes": graph["classes"],
            "calls": dict(graph["calls"]),
            "callers": dict(graph["callers"]),
            "test_map": graph["test_map"],
        }
        print(json.dumps(output, indent=2))
    
    elif cmd == "query" and len(sys.argv) > 2:
        print(json.dumps(query_function(graph, sys.argv[2]), indent=2))
    
    elif cmd == "callers" and len(sys.argv) > 2:
        print(json.dumps(query_callers(graph, sys.argv[2]), indent=2))
    
    elif cmd == "tests" and len(sys.argv) > 2:
        print(json.dumps(query_tests(graph, sys.argv[2]), indent=2))
    
    elif cmd == "summary":
        print(f"Files: {len(set(v['file'] for v in graph['functions'].values()))}")
        print(f"Functions: {len(graph['functions'])}")
        print(f"Classes: {len(graph['classes'])}")
        print(f"Call edges: {sum(len(v) for v in graph['calls'].values())}")
        print(f"Test mappings: {sum(len(v) for v in graph['test_map'].values())}")
    
    else:
        print(f"Unknown command: {cmd}")
        sys.exit(1)
