import base64
import gzip
import importlib.util
import json
import os
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from decimal import Decimal

DB = "probe_py"


class Skip(Exception):
    pass


class Context:
    def __init__(self, host, port, user, password, http, otel, es, serenedb):
        self.host, self.port, self.user, self.password = host, port, user, password
        self.http, self.otel, self.es, self.serenedb = http, otel, es, serenedb
        self._ready = False

    def dsn(self, database=DB):
        dsn = f"host={self.host} port={self.port} user={self.user} dbname={database}"
        return dsn + (f" password={self.password}" if self.password else "")

    def url(self, driver, database=DB):
        auth = self.user + (f":{self.password}" if self.password else "")
        return f"postgresql+{driver}://{auth}@{self.host}:{self.port}/{database}"

    def psycopg(self):
        try:
            import psycopg
        except ImportError:
            raise Skip("pip install 'psycopg[binary]'")
        if not self._ready:
            with psycopg.connect(self.dsn("postgres"), autocommit=True) as admin:
                admin.execute(f"DROP DATABASE IF EXISTS {DB}")
                admin.execute(f"CREATE DATABASE {DB}")
            self._ready = True
        return psycopg

    def connect(self, **kwargs):
        return self.psycopg().connect(self.dsn(), autocommit=True, **kwargs)

    def authorization(self):
        token = base64.b64encode(f"{self.user}:{self.password or ''}".encode()).decode()
        return {"Authorization": f"Basic {token}"}


def error_of(fn):
    try:
        fn()
    except Exception as error:
        return str(error)
    return None


def expect_error(fn, *fragments):
    message = error_of(fn)
    if message is None:
        return "expected an error, got a result"
    if not any(f in message for f in fragments):
        return f"unexpected error: {message.splitlines()[0]}"
    return None


def expect_equal(actual, expected):
    return None if actual == expected else f"expected {expected!r}, got {actual!r}"


def send(method, url, body, headers):
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return response.status, response.read(), dict(response.headers)
    except urllib.error.HTTPError as error:
        return error.code, error.read(), dict(error.headers)


def post(url, body, headers):
    status, payload, _ = send("POST", url, body, headers)
    return status, payload


def psycopg_decimal_parameter_works(ctx):
    with ctx.connect() as conn:
        problem = expect_equal(conn.execute("SELECT %b::DECIMAL(10,2), %t::DECIMAL(10,2)",
                                            (Decimal("3.50"), Decimal("1.25"))).fetchone(),
                               (Decimal("3.50"), Decimal("1.25")))
        if problem:
            return problem
    psycopg = ctx.psycopg()
    with psycopg.connect(ctx.dsn()) as conn:
        return expect_equal(conn.execute("SELECT %s::DECIMAL(10,2) + 1", (Decimal("3.50"),)).fetchone()[0],
                            Decimal("4.50"))


def psycopg_untyped_null_in_values(ctx):
    with ctx.connect() as conn:
        problem = expect_error(lambda: conn.execute("SELECT * FROM (VALUES (%s, 0), (%s, 1)) AS v(p, n)",
                                                    (1, None)).fetchall(),
                               'unexpected field count in "D" message')
        if problem:
            return problem
        problem = expect_equal(conn.execute("SELECT * FROM (VALUES (%s), (%s)) AS v(p)", (1, None)).fetchall(),
                               [("1",), (None,)])
        if problem:
            return f"one column: {problem}"
        return expect_equal(conn.execute("SELECT * FROM (VALUES (%s::INT, 0), (%s::INT, 1)) AS v(p, n)",
                                         (1, None)).fetchall(), [(1, 0), (None, 1)])


def psycopg_float_list_is_double(ctx):
    with ctx.connect() as conn:
        conn.execute("DROP TABLE IF EXISTS probe_vec")
        conn.execute("CREATE TABLE probe_vec (id INT PRIMARY KEY, emb FLOAT[3])")
        conn.execute("INSERT INTO probe_vec SELECT i, [i, i % 7, 1]::FLOAT[3] FROM range(1, 1001) t(i)")
        conn.execute("CREATE INDEX probe_vec_idx ON probe_vec USING inverted (id, emb ivf (metric = 'l2'))")

        def plan(query):
            return "\n".join(row[-1] for row in conn.execute("EXPLAIN " + query, ([5.0, 5.0, 1.0],)).fetchall())
        uncast = plan("SELECT id FROM probe_vec ORDER BY emb <-> %s LIMIT 3")
        if "TOP_N" not in uncast or "Score:" in uncast:
            return f"an uncast float list no longer skips the vector index: {uncast[:300]!r}"
        cast = plan("SELECT id FROM probe_vec ORDER BY emb <-> %s::FLOAT[3] LIMIT 3")
        return None if "Score:" in cast else f"the FLOAT[3] cast no longer uses the vector index: {cast[:300]!r}"


def psycopg_nested_transaction_fails(ctx):
    conn = ctx.connect()
    try:
        def nested():
            with conn.transaction():
                with conn.transaction():
                    conn.execute("SELECT 1")
        return expect_error(nested, "SAVEPOINT", "savepoint", "nesting")
    finally:
        conn.close()


def psycopg_named_cursor_fails(ctx):
    psycopg = ctx.psycopg()
    with psycopg.connect(ctx.dsn()) as conn:
        def named():
            with conn.cursor(name="probe") as cur:
                cur.execute("SELECT 1")
                cur.fetchall()
        return expect_error(named, "syntax error")


def psycopg_stream_and_copy_work(ctx):
    with ctx.connect() as conn:
        conn.execute("DROP TABLE IF EXISTS probe_copy")
        conn.execute("CREATE TABLE probe_copy (id INT, body TEXT, tags TEXT[])")
        with conn.cursor() as cur:
            with cur.copy("COPY probe_copy FROM STDIN") as copy:
                copy.write_row((1, "a", ["x", "y"]))
                copy.write_row((2, None, []))
        streamed = [row[0] for row in conn.cursor().stream("SELECT id FROM probe_copy ORDER BY id")]
        return expect_equal(streamed, [1, 2])


def psycopg_nested_values(ctx):
    from psycopg.types.json import Jsonb
    with ctx.connect() as conn:
        row = conn.execute("SELECT {'a': 1, 'b': 'x'}, to_json({'a': 1, 'b': 'x'}), [1, 2]").fetchone()
        problem = expect_equal(row, (("1", "x"), {"a": 1, "b": "x"}, [1, 2]))
        if problem:
            return problem
        conn.execute("DROP TABLE IF EXISTS probe_jsonb")
        conn.execute("CREATE TABLE probe_jsonb (doc JSONB)")
        conn.execute("INSERT INTO probe_jsonb VALUES (%s)", (Jsonb({"a": 1}),))
        problem = expect_equal(conn.execute("SELECT doc, pg_typeof(doc) FROM probe_jsonb").fetchone(), ({"a": 1}, "json"))
        if problem:
            return f"jsonb column: {problem}"
        for call in ("jsonb_build_object('a', 1)", "'{}'::JSONB @> '{}'::JSONB"):
            problem = expect_error(lambda: conn.execute(f"SELECT {call}").fetchone(), "does not exist", "No function matches")
            if problem:
                return f"{call}: {problem}"
        return expect_equal(conn.execute("SELECT %s", (Jsonb({"a": 1}),)).fetchone(), ({"a": 1},))


def python_timestamp_ns(ctx):
    query = "SELECT TIMESTAMP_NS '2026-01-01 00:00:00.123456789'"
    with ctx.connect() as conn:
        problem = expect_error(lambda: conn.execute(query).fetchone(), "microsecond must be in 0..999999")
        if problem:
            return f"psycopg text: {problem}"
        problem = expect_equal(conn.cursor(binary=True).execute(query).fetchone()[0].microsecond, 123456)
        if problem:
            return f"psycopg binary: {problem}"
        problem = expect_equal(conn.execute(query.replace("SELECT ", "SELECT epoch_ns(") + ")").fetchone()[0] % 1000, 789)
        if problem:
            return f"epoch_ns: {problem}"
        problem = expect_error(lambda: conn.execute("SELECT TIMESTAMP_NS '2026-01-01 00:00:00' < now()").fetchone(),
                               "Cannot compare values of type TIMESTAMP_NS")
        if problem:
            return f"uncast now(): {problem}"
    try:
        import psycopg2
    except ImportError:
        raise Skip("pip install psycopg2-binary")
    conn = psycopg2.connect(ctx.dsn())
    try:
        def read():
            cur = conn.cursor()
            cur.execute(query)
            return cur.fetchone()
        problem = expect_error(read, "microsecond must be in 0..999999")
        return f"psycopg2: {problem}" if problem else None
    finally:
        conn.close()


def psycopg2_client_side_parameters(ctx):
    try:
        import psycopg2
    except ImportError:
        raise Skip("pip install psycopg2-binary")
    ctx.psycopg()
    conn = psycopg2.connect(ctx.dsn())
    try:
        cur = conn.cursor()
        cur.execute("SELECT %s::DECIMAL(10,2), %s, %s::INTEGER", (Decimal("2.5"), None, 3))
        problem = expect_equal(cur.fetchone(), (Decimal("2.50"), None, 3))
        conn.rollback()
        if problem:
            return problem
        def named():
            named_cursor = conn.cursor(name="probe")
            named_cursor.execute("SELECT 1")
        return expect_error(named, "syntax error")
    finally:
        conn.close()


def asyncpg_behaviour(ctx):
    try:
        import asyncio
        import asyncpg
    except ImportError:
        raise Skip("pip install asyncpg")
    ctx.psycopg()

    async def run():
        conn = await asyncpg.connect(host=ctx.host, port=ctx.port, user=ctx.user, password=ctx.password, database=DB)
        try:
            if await conn.fetchval("SELECT $1::DECIMAL(10,2)", Decimal("3.50")) != Decimal("3.50"):
                return "Decimal parameter changed"
            if await conn.fetchval("SELECT $1::FLOAT[3]", [1.0, 2.0, 3.0]) != [1.0, 2.0, 3.0]:
                return "fixed-size array parameter changed"
            if await conn.fetchval("SELECT $1::INT[2]", [1, 2]) != [1, 2]:
                return "fixed-size array parameter changed"
            try:
                async with conn.transaction():
                    cursor = await conn.cursor("SELECT i FROM range(100) t(i) ORDER BY i")
                    if [r[0] for r in await cursor.fetch(2)] + [r[0] for r in await cursor.fetch(1)] != [0, 1, 2]:
                        return "paged cursor changed"
                    await conn.fetchval("SELECT 1")
                    await cursor.fetch(1)
                return "a cursor now survives another statement on its connection"
            except asyncpg.PostgresError as error:
                if error.sqlstate != "22023":
                    return f"unexpected cursor error: {error.sqlstate} {error}"
            try:
                async with conn.transaction():
                    async with conn.transaction():
                        await conn.execute("SELECT 1")
                return "nested transaction now works"
            except Exception as error:
                if "syntax error" not in str(error):
                    return f"unexpected error: {error}"
            return None
        finally:
            await conn.close()

    return asyncio.run(run())


def sqlalchemy_behaviour(ctx):
    try:
        from sqlalchemy import Integer, Numeric, String, create_engine, inspect, text
        from sqlalchemy.dialects.postgresql import insert
        from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
    except ImportError:
        raise Skip("pip install sqlalchemy psycopg2-binary")
    if importlib.util.find_spec("psycopg2") is None:
        raise Skip("pip install psycopg2-binary")
    ctx.psycopg()

    class Base(DeclarativeBase):
        pass

    class Item(Base):
        __tablename__ = "probe_item"
        id: Mapped[int] = mapped_column(Integer, primary_key=True)
        name: Mapped[str] = mapped_column(String(20))
        price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=True)

    engine = create_engine(ctx.url("psycopg2"))
    try:
        with engine.begin() as conn:
            conn.execute(text("DROP TABLE IF EXISTS probe_item"))
        Base.metadata.create_all(engine)
        with Session(engine) as session:
            session.add_all([Item(name="a", price=Decimal("1.50")), Item(name="b", price=None)])
            session.commit()
        with engine.connect() as conn:
            if conn.execute(text("SELECT count(*) FROM probe_item")).scalar() != 2:
                return "ORM insert changed"
        columns = [column["name"] for column in inspect(engine).get_columns("probe_item")]
        if columns != ["id", "name", "price"]:
            return f"reflection: got columns {columns}"

        def nested():
            with Session(engine) as session:
                with session.begin_nested():
                    session.add(Item(name="c"))
                session.commit()
        problem = expect_error(nested, "syntax error")
        if problem:
            return f"begin_nested: {problem}"

        def rows_left(mode):
            with engine.connect() as conn:
                outer = conn.begin()
                try:
                    with Session(bind=conn, join_transaction_mode=mode) as session:
                        session.add(Item(id=100, name=mode[:20]))
                        session.commit()
                        session.add(Item(id=101, name="flushed"))
                        session.flush()
                finally:
                    if outer.is_active:
                        outer.rollback()
            with engine.begin() as conn:
                left = conn.execute(text("SELECT count(*) FROM probe_item WHERE id >= 100")).scalar()
                conn.execute(text("DELETE FROM probe_item WHERE id >= 100"))
                return left
        problem = expect_equal((rows_left("rollback_only"), rows_left("control_fully")), (0, 1))
        if problem:
            return f"rows left by a joined session: {problem}"
        problem = expect_error(lambda: rows_left("create_savepoint"), "syntax error")
        if problem:
            return f"create_savepoint: {problem}"

        def upsert():
            statement = insert(Item.__table__).values(id=1, name="upserted")
            with engine.begin() as conn:
                conn.execute(statement.on_conflict_do_update(index_elements=["id"], set_={"name": statement.excluded.name}))
                return conn.execute(text("SELECT name FROM probe_item WHERE id = 1")).scalar()
        problem = expect_equal(upsert(), "upserted")
        if problem:
            return f"on_conflict_do_update: {problem}"

        def stream():
            with engine.connect() as conn:
                list(conn.execution_options(stream_results=True).execute(text("SELECT 1")))
        problem = expect_error(stream, "syntax error")
        if problem:
            return f"stream_results: {problem}"
    finally:
        engine.dispose()
    engine = create_engine(ctx.url("psycopg"))
    try:
        problem = expect_error(lambda: engine.connect().close(), "rollback() forbidden", "SAVEPOINT")
        if problem:
            return f"psycopg dialect connect: {problem}"
    finally:
        engine.dispose()
    engine = create_engine(ctx.url("psycopg"), use_native_hstore=False)
    try:
        with engine.connect() as conn:
            problem = expect_equal(conn.execute(text("SELECT 7/2")).scalar(), 3)
        if problem:
            return f"psycopg dialect: {problem}"

        def batch_with_null():
            with Session(engine) as session:
                session.add_all([Item(name="d", price=Decimal("1")), Item(name="e", price=None)])
                session.commit()
        problem = expect_error(batch_with_null, 'unexpected field count in "D" message',
                               "current transaction is aborted")
        if problem:
            return f"psycopg dialect batch with a NULL: {problem}"
        problem = expect_error(lambda: inspect(engine).get_columns("probe_item"),
                               'unexpected field count in "D" message')
        return f"psycopg dialect reflection: {problem}" if problem else None
    finally:
        engine.dispose()


def http_login_schemes(ctx):
    if not ctx.http:
        raise Skip("pass --http with the ?api=mcp endpoint")
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).encode()
    psycopg = ctx.psycopg()
    with psycopg.connect(ctx.dsn("postgres"), autocommit=True) as conn:
        conn.execute("DROP ROLE IF EXISTS probe_http_login")
        conn.execute("CREATE ROLE probe_http_login LOGIN PASSWORD 'probe-http-pass'")
    try:
        for login, expected in ((b"probe_http_login:probe-http-pass", 200), (b"probe_http_login:wrong", 401)):
            token = base64.b64encode(login).decode()
            for scheme in ("Basic", "Bearer", "ApiKey"):
                status, _ = post(ctx.http + "/mcp", body,
                                 {"Content-Type": "application/json", "Authorization": f"{scheme} {token}"})
                if status != expected:
                    return f"{scheme} with {login.decode()}: expected {expected}, got {status}"
    finally:
        with psycopg.connect(ctx.dsn("postgres"), autocommit=True) as conn:
            conn.execute("DROP ROLE probe_http_login")
    return None


def mcp_tools(ctx):
    if not ctx.http:
        raise Skip("pass --http with the ?api=mcp endpoint")
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).encode()
    status, _ = post(ctx.http + "/mcp", body, {"Content-Type": "application/json"})
    if status != 401:
        return f"expected 401 without Authorization, got {status}"
    psycopg = ctx.psycopg()
    with psycopg.connect(ctx.dsn("postgres"), autocommit=True) as conn:
        conn.execute("DROP ROLE IF EXISTS probe_mcp_nopw")
        conn.execute("CREATE ROLE probe_mcp_nopw LOGIN")
    try:
        token = base64.b64encode(b"probe_mcp_nopw:").decode()
        status, _ = post(ctx.http + "/mcp", body, {"Content-Type": "application/json", "Authorization": f"Basic {token}"})
    finally:
        with psycopg.connect(ctx.dsn("postgres"), autocommit=True) as conn:
            conn.execute("DROP ROLE probe_mcp_nopw")
    if status != 401:
        return f"expected 401 for a role without a password, got {status}"
    status, payload = post(ctx.http + "/mcp", body, {"Content-Type": "application/json", **ctx.authorization()})
    names = sorted(t["name"] for t in json.loads(payload)["result"]["tools"])
    problem = expect_equal(names, ["check_sql", "describe_object", "list_docs", "list_objects", "read_doc", "search_docs"])
    if problem:
        return problem

    def tool(name, **arguments):
        call = {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                "params": {"name": name, "arguments": arguments}}
        _, answer = post(ctx.http + "/mcp", json.dumps(call).encode(),
                         {"Content-Type": "application/json", **ctx.authorization()})
        return json.loads(answer)["result"]["content"][0]["text"]

    text = tool("check_sql", sql="SELEC 1")
    if not text.startswith("Invalid:"):
        return f"check_sql answered {text[:80]!r}"
    runtime = tool("check_sql", sql="SELECT 1 / x FROM (VALUES (0)) t(x)")
    if not runtime.startswith("Valid. The plan:"):
        return f"check_sql answered a run-time failure with {runtime[:80]!r}"
    if "No documentation at path" not in tool("read_doc", path="no/such-page.md"):
        return "read_doc opened a missing path"
    page = tool("read_doc", path="reference/settings.md")
    if "(Cut at " not in page:
        return "read_doc returned reference/settings.md whole"
    anchor = tool("read_doc", path="sql/indexes/inverted/ranking.md#no-such-heading")
    if not anchor.startswith("path: sql/indexes/inverted/ranking.md#Ranking\n"):
        return f"read_doc answered a missing heading with {anchor[:80]!r}"
    refused = tool("search_docs", query="bm25 -tfidf")
    return None if "exclusion" in refused else f"search_docs accepted an exclusion: {refused[:80]!r}"


def otel_ingest(ctx):
    if not ctx.otel:
        raise Skip("pass --otel with the ?api=otel endpoint")
    marker = f"probe{time.time_ns()}"
    record = {"resourceLogs": [{"resource": {"attributes": [
        {"key": "service.name", "value": {"stringValue": "probe"}}]},
        "scopeLogs": [{"logRecords": [{"timeUnixNano": str(time.time_ns()), "severityText": "INFO",
                                        "body": {"stringValue": f"connection reset {marker}"}}]}]}]}
    body = json.dumps(record).encode()
    headers = {"Content-Type": "application/json"}
    status, _ = post(ctx.otel + "/v1/logs", body, headers)
    if status != 401:
        return f"expected 401 without Authorization, got {status}"
    status, _ = post(ctx.otel + "/v1/logs", body, {**headers, "Content-Encoding": "compress", **ctx.authorization()})
    if status != 415:
        return f"expected 415 for an unsupported encoding, got {status}"
    status, _ = post(ctx.otel + "/otlp/v1/logs", body, {**headers, **ctx.authorization()})
    if status != 404:
        return f"expected 404 for an endpoint with a path, got {status}"
    oversized = gzip.compress(b"{" + b" " * (101 << 20) + b"}", 1)
    status, _ = post(ctx.otel + "/v1/logs", oversized, {**headers, "Content-Encoding": "gzip", **ctx.authorization()})
    if status != 413:
        return f"expected 413 for a body over 100 MiB after decompression, got {status}"
    status, _ = post(ctx.otel + "/v1/logs", b"not gzip", {**headers, "Content-Encoding": "gzip", **ctx.authorization()})
    if status != 400:
        return f"expected 400 for a corrupt gzip body, got {status}"
    status, payload = post(ctx.otel + "/v1/logs", gzip.compress(body),
                           {**headers, "Content-Encoding": "gzip", **ctx.authorization()})
    if (status, payload.strip()) != (200, b"{}"):
        return f"expected 200 {{}} for a gzip body, got {status} {payload[:80]!r}"
    psycopg = ctx.psycopg()
    with psycopg.connect(ctx.dsn("postgres"), autocommit=True) as conn:
        found = conn.execute("SELECT count(*) FROM otel_logs WHERE body @@ %s AND service_name = 'probe'",
                             (marker,)).fetchone()[0]
        for label, predicate in (("a plain time range", "\"timestamp\" > TIMESTAMP_NS '2026-01-01 00:00:00'"),
                                 ("ts_ge", "\"timestamp\" @@ ts_ge(TIMESTAMP_NS '2026-01-01 00:00:00')")):
            plan = "\n".join(row[-1] for row in conn.execute(f"EXPLAIN SELECT body FROM otel_logs WHERE {predicate}"))
            if "Index Filter" not in plan or "Column Filter" in plan:
                return f"{label} no longer goes through the index: {plan[:300]!r}"
        conn.execute("DROP ROLE IF EXISTS probe_otel")
        conn.execute("CREATE ROLE probe_otel LOGIN PASSWORD 'probe-otel-pass'")
    problem = expect_equal(found, 1)
    if problem:
        return problem
    token = base64.b64encode(b"probe_otel:probe-otel-pass").decode()
    as_role = {**headers, "Authorization": f"Basic {token}"}
    try:
        no_privileges = post(ctx.otel + "/v1/logs", body, as_role)
        with psycopg.connect(ctx.dsn("postgres"), autocommit=True) as conn:
            conn.execute("GRANT SELECT ON otel_logs TO probe_otel")
        read_only = post(ctx.otel + "/v1/logs", body, as_role)
    finally:
        with psycopg.connect(ctx.dsn("postgres"), autocommit=True) as conn:
            conn.execute("REVOKE ALL ON otel_logs FROM probe_otel")
            conn.execute("DROP ROLE probe_otel")
    if no_privileges[0] != 503 or b"the OpenTelemetry schema is missing" not in no_privileges[1]:
        return f"expected 503 for a role without privileges, got {no_privileges[0]} {no_privileges[1][:80]!r}"
    return None if read_only[0] == 403 else f"expected 403 for a role that can only read, got {read_only[0]}"


def es_api(ctx):
    if not ctx.es:
        raise Skip("pass --es with the ?api=es endpoint")
    headers = {"Content-Type": "application/json", **ctx.authorization()}

    def call(method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        status, payload, response_headers = send(method, ctx.es + path, data, headers)
        return status, json.loads(payload) if payload.strip() else None, response_headers

    status, root, root_headers = call("GET", "/")
    if status != 200 or root["version"]["number"] != "8.11.0" or root_headers.get("X-Elastic-Product") != "Elasticsearch":
        return f"GET / answered {status} {root}"
    call("DELETE", "/probe_es")
    status, _, _ = call("PUT", "/probe_es", {"mappings": {"properties": {
        "title": {"type": "text"}, "tag": {"type": "keyword"}}}})
    if status != 200:
        return f"index creation answered {status}"
    try:
        document = {"title": "Running shoes", "tag": "Shoes"}
        checks = [
            ("first write", call("PUT", "/probe_es/_doc/1?refresh=true", document)[0], 201),
            ("second write of the same id", call("PUT", "/probe_es/_doc/1", document)[0], 409),
            ("write to a missing index", call("POST", "/probe_missing/_doc", document)[0], 404),
            ("document update", call("POST", "/probe_es/_update/1", {"doc": document})[0], 404),
            ("document delete", call("DELETE", "/probe_es/_doc/1")[0], 404),
        ]

        def hits(query):
            return call("POST", "/probe_es/_search", {"query": query})[1]["hits"]["total"]["value"]

        call("PUT", "/probe_es/_doc/2?refresh=true", {"title": "Running late", "tag": "Other"})
        psycopg = ctx.psycopg()
        with psycopg.connect(ctx.dsn("postgres"), autocommit=True) as conn:
            conn.execute("DELETE FROM es.probe_es WHERE _id = '2'")
            rows = conn.execute("SELECT count(_id) FROM es.\"probe_es$text\" WHERE title @@ 'running'").fetchone()[0]
        count = call("POST", "/probe_es/_count", {"query": {"match": {"title": "running"}}})[1]["count"]
        checks.append(("rows after an SQL delete", rows, 1))
        checks.append(("_count after an SQL delete", count, 1))
        checks += [
            ("no stemming", hits({"match": {"title": "run"}}), 0),
            ("match", hits({"match": {"title": "running"}}), 1),
            ("should ignored next to must", hits({"bool": {"must": [{"match": {"title": "running"}}],
                                                          "should": [{"term": {"tag": "nothing"}}]}}), 1),
            ("should required with minimum_should_match 1",
             hits({"bool": {"must": [{"match": {"title": "running"}}], "should": [{"term": {"tag": "nothing"}}],
                            "minimum_should_match": 1}}), 0),
        ]
        failed = [f"{name}: {actual} instead of {expected}" for name, actual, expected in checks if actual != expected]
        return "; ".join(failed) or None
    finally:
        call("DELETE", "/probe_es")


def shell(ctx, script, *flags, command="shell"):
    if not ctx.serenedb:
        raise Skip("pass --serenedb")
    env = dict(os.environ, **({"PGPASSWORD": ctx.password} if ctx.password else {}))
    result = subprocess.run([ctx.serenedb, command, *flags], input=script, capture_output=True, text=True,
                            timeout=300, env=env)
    return result.stdout + result.stderr


def shell_and_psql_run_locally(ctx):
    problem = expect_equal(shell(ctx, "SELECT 7/2 AS v;\n", ":memory:", "-csv").split(), ["v", "3"])
    if problem:
        return f"shell: {problem}"
    psycopg = ctx.psycopg()
    with psycopg.connect(ctx.dsn(), autocommit=True) as conn:
        conn.execute("DROP TABLE IF EXISTS probe_local")
        conn.execute("CREATE TABLE probe_local (id INT PRIMARY KEY, body TEXT)")
        conn.execute("CREATE INDEX probe_local_idx ON probe_local USING inverted (id, body)")
        conn.execute("INSERT INTO probe_local VALUES (1, 'a')")
        found = conn.execute("SELECT count(*) FROM probe_local WHERE body @@ 'a'").fetchone()[0]
    if found != 1:
        return f"the server found {found} rows instead of 1"
    out = shell(ctx, "EXPLAIN SELECT id FROM probe_local;\nSELECT id FROM probe_local WHERE body @@ 'a';\n",
                "-h", ctx.host, "-p", str(ctx.port), "-U", ctx.user, "-d", DB, "-X", "-A", "-t", command="psql")
    checks = {
        "plans a POSTGRES_SCAN": "POSTGRES_SCAN" in out,
        "fails the search": "TSQUERY expression evaluated outside" in out,
    }
    failed = [name for name, ok in checks.items() if not ok]
    return f"serenedb psql no longer {', '.join(failed)}: {out[:200]!r}" if failed else None


def shell_safe_mode_sandbox(ctx):
    with tempfile.TemporaryDirectory() as allowed, tempfile.TemporaryDirectory() as other:
        with open(os.path.join(allowed, "people.csv"), "w") as f:
            f.write("id,name\n1,ann\n")
        with open(os.path.join(other, "secret.csv"), "w") as f:
            f.write("x\n1\n")
        out = shell(ctx, f"""SET allow_persistent_secrets = false;
SET allowed_directories = ['{allowed}/'];
.safe_mode
SELECT name FROM read_csv('{allowed}/people.csv');
SELECT * FROM read_csv('{other}/secret.csv');
SET allowed_directories = ['/'];
.sh echo escaped
COPY (SELECT 1 AS x) TO '{allowed}/out.parquet' (FORMAT parquet);
""", ":memory:", "-csv")
        checks = {
            "reads the allowed directory": "ann" in out,
            "refuses other paths": "file system operations are disabled by configuration" in out,
            "locks the configuration": "the configuration has been locked" in out,
            "blocks the shell escape": "escaped" not in out,
            "writes inside the allowed directory": os.path.exists(os.path.join(allowed, "out.parquet")),
        }
        failed = [name for name, ok in checks.items() if not ok]
        return f"safe mode no longer {', '.join(failed)}" if failed else None


def shell_picks_format_by_extension(ctx):
    with tempfile.TemporaryDirectory() as work:
        source = os.path.join(work, "people.csv")
        with open(source, "w") as f:
            f.write("id,name\n1,ann\n")
        with open(os.path.join(work, "named.txt"), "w") as f:
            f.write("id,name\n1,ann\n")
        open(os.path.join(work, "book.xlsx"), "w").close()
        known = ["a.csv", "a.tsv", "a.json", "a.jsonl", "a.ndjson", "a.parquet", "a.avro", "a.csv.gz"]
        copies = "\n".join(f"COPY (FROM '{source}') TO '{work}/{name}'{' (HEADER)' if 'sv' in name else ''};"
                           for name in known)
        reads = "\n".join(f"SELECT '{name}=' || name AS v FROM '{work}/{name}';" for name in known)
        out = shell(ctx, f"""SET allow_persistent_secrets = false;
SET allowed_directories = ['{work}/'];
.safe_mode
{copies}
{reads}
FROM '{work}/named.txt';
FROM '{work}/book.xlsx';
SELECT 'reader=' || name AS v FROM read_csv('{work}/named.txt');
SUMMARIZE FROM '{source}';
COPY (FROM '{source}') TO '{work}/bare.csv';
COPY (FROM '{source}') TO '{work}/bare.tsv';
COPY (FROM '{source}') TO '{work}/odd.txt';
COPY (FROM '{source}') TO '{work}/odd.pq';
COPY (FROM '{source}') TO '{work}/array.json' (ARRAY true);
COPY (SELECT 1 AS id) TO '{work}/twice.csv';
COPY (SELECT 2 AS id) TO '{work}/twice.csv';
""", ":memory:", "-csv")

        def written(name):
            with open(os.path.join(work, name)) as f:
                return f.read()

        checks = {
            "opens every known extension by name": all(f"{name}=ann" in out for name in known),
            "refuses an unknown extension in the sandbox": f"Table with name {work}/named.txt does not exist" in out,
            "refuses xlsx in the sandbox": f"Table with name {work}/book.xlsx does not exist" in out,
            "reads an unknown extension through a reader": "reader=ann" in out,
            "profiles with SUMMARIZE": "approx_unique" in out and "null_percentage" in out,
            "leaves the header out of .csv and .tsv": written("bare.csv") == "1,ann\n" and written("bare.tsv") == "1\tann\n",
            "writes unknown extensions as tab-separated text": written("odd.txt") == written("odd.pq") == "1\tann\n",
            "writes one JSON object per line": written("a.json") == '{"id":1,"name":"ann"}\n',
            "writes a JSON array with ARRAY true": written("array.json").startswith("["),
            "replaces an existing file": written("twice.csv") == "2\n",
        }
    failed = [name for name, ok in checks.items() if not ok]
    return f"the shell no longer {', '.join(failed)}: {out[:300]!r}" if failed else None


def shell_docs_offline(ctx):
    out = shell(ctx, "", "--safe", "-csv", "-c", "SELECT kind, path FROM sdb_docs.object('ts_levenshtein')")
    return None if "function" in out and "sql/functions/search/full-text.md" in out else f"unexpected output: {out[:200]}"


def shell_docs_command(ctx):
    if not ctx.serenedb:
        raise Skip("pass --serenedb")

    def docs(argument):
        return subprocess.run([ctx.serenedb, "shell", "--safe", "-csv", "-c", f".docs {argument}"],
                              capture_output=True, text=True, timeout=300)

    misspelled = docs("ts_levenstein")
    missing = docs("no/such-page.md")
    checks = {
        "fails a misspelled name": misspelled.returncode == 1 and "ts_levenshtein" in misspelled.stdout + misspelled.stderr,
        "answers a missing path with search hits": missing.returncode == 0 and "Documentation matching" in missing.stdout,
        "prints paths in menus": ".docs sql/" in docs("--kind tokenizer").stdout,
    }
    failed = [name for name, ok in checks.items() if not ok]
    return f".docs no longer {', '.join(failed)}" if failed else None


def shell_files(ctx):
    with tempfile.TemporaryDirectory() as work:
        source = os.path.join(work, "people.csv")
        with open(source, "w") as f:
            f.write("id,name\n1,ann\n")
        open(os.path.join(work, "book.xlsx"), "w").close()
        out = shell(ctx, f"""COPY (FROM '{source}') TO '{work}/out.parquet' (COMPRESSION zstd);
SELECT 'rows-' || num_rows AS v FROM parquet_file_metadata('{work}/*.parquet');
SELECT DISTINCT 'codec-' || compression AS v FROM parquet_metadata('{work}/out.parquet');
COPY (FROM '{source}') TO '{work}/parts' (FORMAT parquet, PARTITION_BY (name));
FROM '{work}/book.xlsx';
COPY (SELECT 1 AS x) TO '{work}/new.xlsx';
FROM st_read('{work}/x.shp');
ATTACH '{work}/x.sqlite' AS s (TYPE sqlite);
ATTACH '{work}/x.db' AS d;
INSTALL excel;
SELECT getenv('HOME') IS NOT NULL AS has_getenv;
""", ":memory:", "-csv")

        checks = {
            "counts Parquet rows from metadata": "rows-1" in out,
            "compresses Parquet with zstd": "codec-ZSTD" in out,
            "partitions Parquet output": os.path.isdir(os.path.join(work, "parts", "name=ann")),
            "refuses to read xlsx": "No extension found that is capable of reading" in out,
            "refuses to write xlsx": "Copy Function with name xlsx does not exist" in out,
            "has no st_read": "Table Function with name st_read does not exist" in out,
            "has no SQLite": 'Unrecognized storage type "sqlite"' in out,
            "opens no other database files": "database files are not supported" in out,
            "has no INSTALL": 'syntax error at or near "excel"' in out,
            "has getenv": "has_getenv\ntrue" in out,
        }
        database = shell(ctx, "SELECT 1;\n", os.path.join(work, "my.db"), "-csv")
        checks["opens no database files"] = "opens no database files" in database
    failed = [name for name, ok in checks.items() if not ok]
    return f"the shell no longer {', '.join(failed)}" if failed else None


PROBES = [
    ("psycopg-decimal-parameter-works", psycopg_decimal_parameter_works,
     ["skills/serenedb-apps/references/drivers.md"]),
    ("psycopg-untyped-null-in-values", psycopg_untyped_null_in_values,
     ["skills/serenedb-apps/SKILL.md", "skills/serenedb-apps/references/drivers.md"]),
    ("psycopg-float-list-is-double", psycopg_float_list_is_double,
     ["skills/serenedb-apps/SKILL.md", "skills/serenedb-search/references/vector-geo.md"]),
    ("psycopg-nested-transaction-fails", psycopg_nested_transaction_fails,
     ["skills/serenedb-apps/SKILL.md", "skills/serenedb-apps/references/drivers.md"]),
    ("psycopg-named-cursor-fails", psycopg_named_cursor_fails,
     ["skills/serenedb-apps/SKILL.md", "skills/serenedb-apps/references/drivers.md"]),
    ("psycopg-stream-and-copy-work", psycopg_stream_and_copy_work,
     ["skills/serenedb-apps/SKILL.md", "skills/serenedb-apps/references/drivers.md"]),
    ("psycopg-nested-values", psycopg_nested_values,
     ["skills/serenedb-apps/SKILL.md", "skills/serenedb-apps/references/drivers.md"]),
    ("python-timestamp-ns", python_timestamp_ns,
     ["skills/serenedb-apps/SKILL.md", "skills/serenedb-apps/references/drivers.md",
      "skills/serenedb-observability/SKILL.md"]),
    ("psycopg2-client-side-parameters", psycopg2_client_side_parameters,
     ["skills/serenedb-apps/references/drivers.md"]),
    ("asyncpg-behaviour", asyncpg_behaviour,
     ["skills/serenedb-apps/SKILL.md", "skills/serenedb-apps/references/drivers.md"]),
    ("sqlalchemy-behaviour", sqlalchemy_behaviour,
     ["skills/serenedb-apps/SKILL.md", "skills/serenedb-apps/references/drivers.md"]),
    ("http-login-schemes", http_login_schemes,
     ["skills/serenedb-docs/references/mcp.md", "skills/serenedb-setup/SKILL.md"]),
    ("mcp-tools", mcp_tools,
     ["skills/serenedb-docs/SKILL.md", "skills/serenedb-docs/references/tools.md", "skills/serenedb-docs/references/mcp.md",
      "skills/serenedb-docs/references/errata.md"]),
    ("otel-ingest", otel_ingest,
     ["skills/serenedb-observability/SKILL.md"]),
    ("es-api", es_api,
     ["skills/serenedb-search/references/elasticsearch.md"]),
    ("shell-and-psql-run-locally", shell_and_psql_run_locally,
     ["skills/serenedb-docs/SKILL.md", "skills/serenedb-docs/references/errata.md", "skills/serenedb-sql/SKILL.md"]),
    ("shell-safe-mode-sandbox", shell_safe_mode_sandbox,
     ["skills/serenedb-files/SKILL.md"]),
    ("shell-picks-format-by-extension", shell_picks_format_by_extension,
     ["skills/serenedb-files/SKILL.md"]),
    ("shell-docs-offline", shell_docs_offline,
     ["skills/serenedb-docs/SKILL.md", "skills/serenedb-docs/references/tools.md"]),
    ("shell-docs-command", shell_docs_command,
     ["skills/serenedb-docs/SKILL.md", "skills/serenedb-docs/references/tools.md"]),
    ("shell-files", shell_files,
     ["skills/serenedb-files/SKILL.md", "skills/serenedb-data/SKILL.md"]),
]
