#!/usr/bin/env python3
import argparse
import fnmatch
import importlib.util
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROBES = ROOT / "tests" / "probes"
PROBE_RE = re.compile(r"^-- probe: (\S+)\s*$")
BACKS_RE = re.compile(r"^-- backs: (.+)$")
EXPECT = "-- expect:"
PRELUDE = "\\pset null <null>\n"


class Probe:
    def __init__(self, name, source, line):
        self.name = name
        self.source = source
        self.line = line
        self.backs = []
        self.body = []
        self.expected = []

    @property
    def where(self):
        return f"{self.source.relative_to(ROOT)}:{self.line}"


def parse(path):
    probes = []
    current = None
    in_expect = False
    for number, line in enumerate(path.read_text().splitlines(), 1):
        match = PROBE_RE.match(line)
        if match:
            current = Probe(match.group(1), path, number)
            probes.append(current)
            in_expect = False
            continue
        if current is None:
            continue
        match = BACKS_RE.match(line)
        if match and not current.body:
            current.backs.extend(b.strip() for b in match.group(1).split(","))
        elif line.strip() == EXPECT:
            in_expect = True
        elif in_expect:
            if line.startswith("-- "):
                current.expected.append(line[3:])
            elif line == "--":
                current.expected.append("")
            elif line.strip():
                raise SystemExit(f"{path}:{number}: expected lines start with '-- '")
        else:
            current.body.append(line)
    return probes


class Server:
    def __init__(self, args):
        self.env = dict(os.environ, PGHOST=args.host, PGPORT=str(args.port), PGUSER=args.user)
        if args.password:
            self.env["PGPASSWORD"] = args.password
        self.psql = args.psql

    def run(self, database, script, extra_env, variables):
        env = dict(self.env, PGDATABASE=database, **extra_env)
        command = [self.psql, "-X", "-A", "-t", "-q", "-v", "ON_ERROR_STOP=0"]
        for key, value in variables.items():
            command += ["-v", f"{key}={value}"]
        result = subprocess.run(command, input=PRELUDE + script, capture_output=True, text=True,
                                env=env, timeout=600)
        return result.stdout, result.stderr

    def admin(self, sql):
        result = subprocess.run([self.psql, "-X", "-q", "-d", "postgres", "-c", sql],
                                capture_output=True, text=True, env=self.env, timeout=600)
        if result.returncode != 0:
            raise SystemExit(f"psql failed: {result.stderr.strip()}")


def check_backs(probe, problems):
    for back in probe.backs:
        if not (ROOT / back).is_file():
            problems.append(f"{probe.where}: {probe.name} backs {back}, which does not exist")


def run_sql_probes(server, probes, tmp, problems, verbose):
    passed = 0
    for index, probe in enumerate(probes):
        database = f"probe_{index}"
        server.admin(f"DROP DATABASE IF EXISTS {database}")
        server.admin(f"CREATE DATABASE {database}")
        work = Path(tempfile.mkdtemp(dir=tmp))
        try:
            stdout, stderr = server.run(database, "\n".join(probe.body) + "\n",
                                        {"PROBE_KEY_ID": "AKIAPROBE", "PROBE_SECRET": "probe-secret",
                                         "PROBE_TMP": str(work)},
                                        {"probe_tmp": str(work), "probe_db": database})
        finally:
            server.admin(f"DROP DATABASE IF EXISTS {database}")
        actual = stdout.splitlines()
        if actual == probe.expected:
            passed += 1
            if verbose:
                print(f"ok   {probe.name}")
            continue
        problems.append(f"{probe.where}: {probe.name} changed; update {', '.join(probe.backs) or 'the skills'}\n"
                        f"  expected: {probe.expected}\n  actual:   {actual}\n"
                        + "".join(f"  stderr: {line}\n" for line in stderr.splitlines()[:6]))
    return passed


def run_python_probes(args, problems, verbose):
    path = PROBES / "probes.py"
    spec = importlib.util.spec_from_file_location("probes", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    context = module.Context(host=args.host, port=args.port, user=args.user, password=args.password,
                             http=args.http, otel=args.otel, es=args.es, serenedb=args.serenedb)
    passed = total = 0
    for name, fn, backs in module.PROBES:
        if args.only and not fnmatch.fnmatch(name, args.only):
            continue
        total += 1
        for back in backs:
            if not (ROOT / back).is_file():
                problems.append(f"{path.relative_to(ROOT)}: {name} backs {back}, which does not exist")
        try:
            outcome = fn(context)
        except module.Skip as skip:
            print(f"skip {name}: {skip}")
            total -= 1
            continue
        except Exception as error:
            outcome = f"raised {type(error).__name__}: {error}"
        if outcome is None:
            passed += 1
            if verbose:
                print(f"ok   {name}")
        else:
            problems.append(f"{path.relative_to(ROOT)}: {name} changed; update {', '.join(backs)}\n  {outcome}")
    return passed, total


def main():
    parser = argparse.ArgumentParser(description="Check the server behaviour the skills state.")
    parser.add_argument("--host", default=os.environ.get("PGHOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PGPORT", "7890")))
    parser.add_argument("--user", default=os.environ.get("PGUSER", "postgres"))
    parser.add_argument("--password", default=os.environ.get("PGPASSWORD"))
    parser.add_argument("--http", help="base URL of an ?api=mcp endpoint, such as http://127.0.0.1:8080")
    parser.add_argument("--otel", help="base URL of an ?api=otel endpoint, such as http://127.0.0.1:4318")
    parser.add_argument("--es", help="base URL of an ?api=es endpoint, such as http://127.0.0.1:9200")
    parser.add_argument("--serenedb", default=os.environ.get("SERENEDB") or shutil.which("serenedb"),
                        help="serenedb binary for the shell probes")
    parser.add_argument("--psql", default=shutil.which("psql") or "psql")
    parser.add_argument("--only", help="run only probes whose name matches this glob")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    probes = [p for f in sorted(PROBES.glob("*.sql")) for p in parse(f)]
    if args.only:
        probes = [p for p in probes if fnmatch.fnmatch(p.name, args.only)]
    names = [p.name for p in probes]
    problems = [f"duplicate probe name {n}" for n in sorted({n for n in names if names.count(n) > 1})]
    for probe in probes:
        check_backs(probe, problems)

    server = Server(args)
    with tempfile.TemporaryDirectory(prefix="probes-") as tmp:
        os.chmod(tmp, 0o777)
        sql_passed = run_sql_probes(server, probes, tmp, problems, args.verbose)
    py_passed, py_total = run_python_probes(args, problems, args.verbose)
    for problem in problems:
        print(problem)
    print(f"sql probes {sql_passed}/{len(probes)}, python probes {py_passed}/{py_total}; {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
