import base64
import contextlib
import gzip
import http.server
import importlib.util
import json
import os
import re
import socket
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from decimal import Decimal

DB = "probe_py"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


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


def sql_blocks(path, names):
    with open(os.path.join(ROOT, path)) as f:
        text = f.read()
    for name, value in names.items():
        text = text.replace(f"<{name}>", value)
    return re.findall(r"^```sql\n(.*?)^```", text, re.S | re.M)


def plan_of(conn, query):
    return "\n".join(row[-1] for row in conn.execute("EXPLAIN " + query).fetchall())


class ModelStub(http.server.BaseHTTPRequestHandler):
    """Answers like a model provider and keeps the texts it was sent."""

    def log_message(self, *_):
        pass

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        text = request["input"] if "input" in request else request["messages"][-1]["content"]
        self.server.texts.append(text)
        status, answer = 200, {}
        if "refuse me" in text:
            status = 400
        elif self.path == "/v1/embeddings":
            answer["data"] = [{"index": i, "embedding": [t.count("refund"), t.count("ship"), 1]}
                              for i, t in enumerate(text)]
        elif self.path == "/v1/chat/completions":
            reply = json.dumps({"category": "billing", "match": True, "score": 0.5})
            answer["choices"] = [{"message": {"content": reply if "response_format" in request else "an answer"}}]
        else:
            status = 404
        payload = json.dumps(answer).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


class ModelServer(http.server.ThreadingHTTPServer):
    request_queue_size = 128


@contextlib.contextmanager
def model(conn, path=""):
    stub = ModelServer(("127.0.0.1", 0), ModelStub)
    stub.texts, stub.secret = [], f"probe_model_{stub.server_port}"
    threading.Thread(target=stub.serve_forever, daemon=True).start()
    conn.execute(f"CREATE SECRET {stub.secret} (TYPE openai, model 'm', "
                 f"base_url 'http://127.0.0.1:{stub.server_port}{path}')")
    try:
        conn.execute("SET sdb_ai_max_retries = 0")
        answer = error_of(lambda: conn.execute(f"SELECT ai_embed('x', 'm', secret_name := '{stub.secret}')"))
        if not stub.texts:
            raise Skip(f"the server can't reach a model on this machine: {answer}")
        stub.texts.clear()
        yield stub
    finally:
        conn.execute(f"DROP SECRET {stub.secret}")
        stub.shutdown()
        stub.server_close()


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


def ai_requests(ctx):
    with ctx.connect() as conn, model(conn) as stub:
        secret = f"secret_name := '{stub.secret}'"
        ask = f"ai_generate(body, {secret})"
        conn.execute("CREATE TABLE probe_ai AS SELECT i AS id, 'text ' || i AS body FROM range(40) t(i)")
        conn.execute(f"CREATE VIEW probe_ai_view AS SELECT id, {ask} AS answer FROM probe_ai")

        def requests(query):
            stub.texts.clear()
            conn.execute(query)
            return len(stub.texts)
        sent = {
            "every row": requests(f"SELECT {ask} FROM probe_ai"),
            "LIMIT": requests(f"SELECT {ask} FROM probe_ai LIMIT 5"),
            "ORDER BY and LIMIT": requests(f"SELECT {ask} FROM probe_ai ORDER BY id LIMIT 5"),
            "both in a subquery": requests(f"SELECT {ask} FROM (SELECT * FROM probe_ai ORDER BY id LIMIT 5) t"),
            "a plain condition": requests(f"SELECT id FROM probe_ai WHERE ai_filter(body, 'is it short?', {secret}) AND id < 5"),
            "another column of a view": requests("SELECT id FROM probe_ai_view"),
            "ai_embed": requests(f"SELECT ai_embed(body, 'm', {secret}) FROM probe_ai"),
            "ai_similarity": requests(f"SELECT ai_similarity(body, 'x', 'm', {secret}) FROM probe_ai"),
        }
    return expect_equal(sent, {"every row": 40, "LIMIT": 5, "ORDER BY and LIMIT": 40, "both in a subquery": 5,
                               "a plain condition": 5, "another column of a view": 40, "ai_embed": 1,
                               "ai_similarity": 1})


def ai_failed_rows(ctx):
    with ctx.connect() as conn, model(conn) as stub:
        conn.execute("CREATE TABLE probe_ai_fill (id INT PRIMARY KEY, body TEXT, label TEXT)")
        conn.execute("INSERT INTO probe_ai_fill (id, body) VALUES (1, 'a'), (2, 'refuse me'), (3, NULL), (4, 'b')")

        def fill(labels):
            stub.texts.clear()
            conn.execute(f"UPDATE probe_ai_fill SET label = ai_classify(body, {labels}, secret_name := '{stub.secret}') "
                         "WHERE label IS NULL")

        def outcome():
            labelled = conn.execute("SELECT string_agg(id::text, ',' ORDER BY id) FROM probe_ai_fill WHERE label = 'billing'")
            return labelled.fetchone()[0], len(stub.texts)
        problem = expect_error(lambda: fill("['billing', 'bug']"), "HTTP 400") or expect_equal(outcome()[0], None)
        if problem:
            return f"a failed row: {problem}"
        conn.execute("SET sdb_ai_throw_on_error = false")
        seen = []
        for labels in ("['bug', 'question']", "['billing', 'bug']", "['billing', 'bug']"):
            fill(labels)
            seen.append(outcome())
        problem = expect_equal(seen, [(None, 3), ("1,4", 3), ("1,4", 1)])
        if problem:
            return f"no label fits, then one fits, then again: {problem}"
        conn.execute("SET sdb_ai_max_api_calls_per_query = 1")
        return expect_error(lambda: conn.execute(f"SELECT ai_generate('text ' || i, secret_name := '{stub.secret}') "
                                                 "FROM range(9) t(i)"), "sdb_ai_max_api_calls_per_query")


def ai_arguments(ctx):
    with ctx.connect() as conn, model(conn) as stub:
        secret = f"secret_name := '{stub.secret}'"
        row = conn.execute(f"SELECT ai_embed(%s, 'm', {secret})::FLOAT[3], ai_generate(%s, {secret})",
                           ("a refund", "b")).fetchone()
        problem = expect_equal((row, sorted(map(str, stub.texts))),
                               (([1.0, 0.0, 1.0], "an answer"), ["['a refund']", "b"]))
        if problem:
            return f"texts as parameters: {problem}"
        for call in (f"ai_rerank(%s, 'b', {secret})", f"ai_classify('b', [%s, 'bug'], {secret})",
                     f"ai_generate('b', system_prompt := %s, {secret})"):
            problem = expect_error(lambda: conn.execute(f"SELECT {call}", ("x",)), "must be a constant value")
            if problem:
                return f"{call}: {problem}"
        with conn.transaction():
            conn.execute("SELECT set_config('app.query', %s, true)", ("refund",))
            score = conn.execute(f"SELECT ai_rerank(current_setting('app.query'), 'b', {secret})").fetchone()[0]
        problem = expect_equal(score, 0.5)
        if problem:
            return f"current_setting: {problem}"
        for name in ("ai_complete", "ai_summarize"):
            problem = expect_error(lambda: conn.execute(f"SELECT {name}('x')"), f"{name} does not exist")
            if problem:
                return f"{name}: {problem}"
        conn.execute("CREATE TABLE probe_ai_stored (body TEXT, emb FLOAT[3] GENERATED ALWAYS AS "
                     f"(ai_embed(body, 'm', {secret})::FLOAT[3]) STORED)")
        insert = "INSERT INTO probe_ai_stored (body) VALUES (%s)"
        conn.execute(insert, ("ship it",))
        problem = (expect_equal(conn.execute("SELECT emb FROM probe_ai_stored").fetchall(), [([0.0, 1.0, 1.0],)])
                   or expect_error(lambda: conn.execute(insert, ("refuse me",)), "HTTP 400")
                   or expect_error(lambda: conn.execute("ALTER TABLE probe_ai_stored ADD COLUMN n INT "
                                                        "GENERATED ALWAYS AS (length(body)) STORED"), "generated columns"))
        if problem:
            return f"a stored generated column: {problem}"
        conn.execute("SET sdb_ai_throw_on_error = false")
        conn.execute(insert, ("refuse me",))
        stub.texts.clear()
        conn.execute("UPDATE probe_ai_stored SET body = body WHERE emb IS NULL")
        if stub.texts != [["refuse me"]]:
            return f"updating the text sent {stub.texts}"
    with ctx.connect() as conn, model(conn, path="/v1") as stub:
        problem = expect_error(lambda: conn.execute(f"SELECT ai_generate('x', secret_name := '{stub.secret}')"), "HTTP 404")
    return f"a base_url that ends in /v1: {problem}" if problem else None


def ai_secrets_and_roles(ctx):
    serened = os.path.join(os.path.dirname(ctx.serenedb or ""), "serened")
    if not os.path.isfile(serened):
        raise Skip("needs serened next to the --serenedb binary")
    psycopg = ctx.psycopg()
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]

    def connect(user="postgres"):
        return psycopg.connect(f"host=127.0.0.1 port={port} user={user} password=probe-pass dbname=postgres", autocommit=True)

    @contextlib.contextmanager
    def server_of_its_own(data):
        process = subprocess.Popen([serened, data, f"--listen=postgres://127.0.0.1:{port}"],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            deadline = time.monotonic() + 60
            while error_of(lambda: connect().close()):
                if process.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("serened did not start")
                time.sleep(0.1)
            yield
        finally:
            process.terminate()
            process.wait()

    def ask(conn, secret):
        return conn.execute(f"SELECT ai_generate('x', secret_name := '{secret}')").fetchone()[0]
    with tempfile.TemporaryDirectory() as data:
        with server_of_its_own(data), connect() as admin, model(admin) as stub:
            options = f"(TYPE openai, base_url 'http://127.0.0.1:{stub.server_port}', model 'm')"
            admin.execute(f"CREATE SECRET probe_plain {options}")
            admin.execute(f"CREATE PERSISTENT SECRET probe_kept {options}")
            admin.execute("CREATE SECRET probe_far (TYPE openai, base_url 'http://model.invalid', model 'm')")
            admin.execute("CREATE ROLE probe_app LOGIN PASSWORD 'probe-pass'")
            admin.execute("ALTER ROLE probe_app SET sdb_ai_text_default_secret = 'probe_kept'")
            with connect("probe_app") as app:
                problem = (expect_error(lambda: ask(admin, "probe_far"), "insecure endpoint")
                           or expect_error(lambda: ask(app, "probe_kept"), "permission denied for secret")
                           or expect_error(lambda: app.execute("SELECT ai_generate('x')"), "no secret given")
                           or expect_error(lambda: app.execute("SET sdb_ai_allow_insecure_endpoint = true"), "permission denied"))
            if problem:
                return problem
            admin.execute("SET GLOBAL sdb_ai_allow_insecure_endpoint = true")
            if "insecure endpoint" in error_of(lambda: ask(admin, "probe_far")):
                return "sdb_ai_allow_insecure_endpoint no longer allows plain http"
            for kind in ("text", "embedding"):
                admin.execute(f"SET GLOBAL sdb_ai_{kind}_default_secret = 'probe_kept'")
            with connect("probe_app") as app:
                row = app.execute("SELECT ai_generate('x'), ai_embed('ship', 'm')::FLOAT[3]").fetchone() + (ask(app, "probe_kept"),)
            problem = expect_equal(row, ("an answer", [0.0, 1.0, 1.0], "an answer"))
            if problem:
                return f"a role with the default secret: {problem}"
        with server_of_its_own(data), connect() as admin:
            admin.execute("SET sdb_ai_max_retries = 0")
            errors = {secret: "not found" in error_of(lambda: ask(admin, secret)) for secret in ("probe_plain", "probe_kept")}
            default = admin.execute("SELECT current_setting('sdb_ai_text_default_secret')").fetchone()[0]
    return expect_equal((errors, default), ({"probe_plain": True, "probe_kept": False}, ""))


def rag_skeleton(ctx):
    question = "How long does a refund take?"
    with ctx.connect() as conn, model(conn) as stub:
        build, answer = sql_blocks("skills/serenedb-ai/references/rag.md", {
            "articles": "probe_articles", "id": "id", "body": "body", "n": "3", "embedding model": "m", "secret": stub.secret})
        conn.execute("CREATE TABLE probe_articles (id INT, body TEXT)")
        conn.execute("INSERT INTO probe_articles VALUES (7, E'Ask first.\n\nA refund takes five days.'), "
                     "(8, 'We ship on Mondays.'), (9, NULL)")
        conn.execute(build)
        conn.execute("PREPARE probe_answer AS " + answer)
        plan = plan_of(conn, f"EXECUTE probe_answer('{question}')")
        if plan.count("Score:") != 2 or plan.count("Top: 50") != 2 or "Exact:" in plan:
            return f"a branch no longer reads the index: {plan}"
        stub.texts.clear()
        conn.execute(f"EXECUTE probe_answer('{question}')")
        prompt = stub.texts[-1]
    if not prompt.startswith(f"Question: {question}\n\nArticles:\n[7] A refund takes five days.\n\n"):
        return f"the best chunk no longer comes first: {prompt!r}"
    return None if "[8] We ship on Mondays." in prompt else f"the prompt lost a chunk: {prompt!r}"


def knn_shapes(ctx):
    vector = "[5, 5, 1]::FLOAT[3]"
    distance = f"emb <=> {vector}"
    served = [
        f"SELECT id FROM probe_knn ORDER BY {distance} LIMIT 3",
        f"SELECT id, {distance} AS d FROM probe_knn WHERE grp < 3 ORDER BY d LIMIT 3",
        f"SELECT id, round(d::NUMERIC, 3) AS r FROM (SELECT id, {distance} AS d FROM probe_knn ORDER BY d LIMIT 3) t "
        "ORDER BY r, id",
        f"SELECT name FROM (SELECT grp, {distance} AS d FROM probe_knn ORDER BY d LIMIT 3) t "
        "JOIN probe_grp USING (grp) ORDER BY d",
    ]
    read_every_row = [
        f"SELECT id FROM probe_knn ORDER BY {distance}, id LIMIT 3",
        f"SELECT id, round(({distance})::NUMERIC, 3) AS d FROM probe_knn ORDER BY d LIMIT 3",
        f"SELECT id FROM probe_knn ORDER BY 1 - ({distance}) DESC LIMIT 3",
        f"WITH q AS (SELECT {vector} AS v) SELECT id FROM probe_knn, q ORDER BY emb <=> v LIMIT 3",
        f"SELECT id FROM probe_knn ORDER BY emb <=> (SELECT {vector}) LIMIT 3",
        f"SELECT id FROM probe_knn JOIN probe_grp USING (grp) ORDER BY {distance} LIMIT 3",
        f"SELECT id FROM probe_knn WHERE grp IN (SELECT grp FROM probe_grp) ORDER BY {distance} LIMIT 3",
    ]
    with ctx.connect() as conn:
        conn.execute("CREATE TABLE probe_knn AS SELECT i AS id, i % 7 AS grp, [i, i % 7, 1]::FLOAT[3] AS emb FROM range(1000) t(i)")
        conn.execute("CREATE TABLE probe_grp AS SELECT i AS grp, 'group ' || i AS name FROM range(7) t(i)")
        conn.execute("CREATE INDEX probe_knn_idx ON probe_knn USING inverted (id, grp, emb hnsw (metric = 'cosine'))")
        changed = [query for query in served if "TOP_N" in plan_of(conn, query)]
        changed += [query for query in read_every_row if "TOP_N" not in plan_of(conn, query)]
    return f"the planner decides otherwise on {changed}" if changed else None


def load_order(ctx):
    rows = ("SELECT i, 'SKU-' || i, 'name ' || hash(i) % 5000 || ' ' || hash(i * 7) % 5000, "
            "'words ' || hash(i * 3) % 20000 || ' ' || hash(i * 5) % 20000 FROM range({}, {}) t(i)")
    one = [rows.format(0, 200000)]
    many = [rows.format(i * 1000, i * 1000 + 1000) for i in range(50)]
    with ctx.connect() as conn:
        conn.execute("CREATE TEXT SEARCH DICTIONARY probe_load_en AS split_text(case := 'lower') WITH (frequency, norm)")
        tables = []

        def seconds(selects, keys_first):
            table = f"probe_load_{len(tables)}"
            tables.append(table)
            conn.execute(f"CREATE TABLE {table} (id INT, sku TEXT, name TEXT, body TEXT)")
            load = [f"INSERT INTO {table} {select}" for select in selects]
            keys = [f"ALTER TABLE {table} ADD PRIMARY KEY (id)", f"ALTER TABLE {table} ADD UNIQUE (sku)",
                    f"CREATE INDEX {table}_idx ON {table} USING inverted (id, sku, name probe_load_en, body probe_load_en)"]
            marks = [time.monotonic()]
            for step in (keys, load) if keys_first else (load, keys):
                for statement in step:
                    conn.execute(statement)
                marks.append(time.monotonic())
            return marks[2] - marks[0], marks[2] - marks[1] if keys_first else marks[1] - marks[0]
        first = min(seconds(one, True) for _ in range(2))[0]
        after = min(seconds(one, False) for _ in range(2))[0]
        if first > after:
            return f"one statement: {first:.2f} s with the keys in place, {after:.2f} s with the keys added afterwards"
        indexed = min(seconds(many, True)[1] for _ in range(2))
        bare = min(seconds(many, False)[1] for _ in range(2))
    return f"many transactions: {indexed:.2f} s into an indexed table, {bare:.2f} s into a bare one" if indexed < bare else None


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


def telemetry_skeletons(ctx):
    if not ctx.otel:
        raise Skip("pass --otel with the ?api=otel endpoint")
    service, start = f"probe{time.time_ns()}", 978350400
    window = {"start": "2001-01-01 12:00:00", "30 minutes before": "2001-01-01 11:30:00",
              "30 minutes after": "2001-01-01 12:30:00", "service": service}

    def export(signal, resource, scope, records):
        attributes = [{"key": "service.name", "value": {"stringValue": service}}]
        body = {resource: [{"resource": {"attributes": attributes}, scope: [records]}]}
        status, answer = post(f"{ctx.otel}/v1/{signal}", json.dumps(body).encode(),
                              {"Content-Type": "application/json", **ctx.authorization()})
        if status != 200:
            raise RuntimeError(f"/v1/{signal} answered {status} {answer[:200]!r}")

    def span(trace, number, name, at, ms, status=0, **attributes):
        nanos = (start + at) * 10**9
        return {"traceId": f"{trace:032x}", "spanId": f"{trace * 10 + number:016x}", "name": name, "kind": 2,
                "parentSpanId": f"{trace * 10 + 1:016x}" if number > 1 else "", "status": {"code": status},
                "startTimeUnixNano": str(nanos), "endTimeUnixNano": str(nanos + ms * 10**6),
                "attributes": [{"key": key.replace("__", "."), "value": {"stringValue": str(value)}}
                               for key, value in attributes.items()]}
    spans, logs = [], []
    for trace in range(1, 91):
        at, shard = (trace - 31) * 10, trace % 2
        slow = at >= 0 and shard == 1
        spans += [span(trace, 1, "GET /probe", at, 950 if slow else 70, trace % 3, http__route="/probe"),
                  span(trace, 2, "query", at, 900 if slow else 20, db__shard=shard)]
        if slow:
            logs.append({"timeUnixNano": str((start + at) * 10**9), "severityText": "ERROR",
                         "traceId": f"{trace:032x}", "body": {"stringValue": "pool exhausted"}})
    tokens = {"gen_ai__request__model": service, "gen_ai__usage__output_tokens": 20}
    spans += [span(99, 1, "invoke_agent", 0, 9, gen_ai__operation__name="invoke_agent", gen_ai__usage__input_tokens=1000, **tokens),
              span(99, 2, "chat", 0, 5, gen_ai__operation__name="chat", gen_ai__usage__input_tokens=700, **tokens),
              span(99, 3, "chat", 1, 5, gen_ai__operation__name="chat", gen_ai__usage__input_tokens=300, **tokens),
              span(99, 4, "execute_tool", 2, 10**9, gen_ai__operation__name="execute_tool", gen_ai__tool__name=service)]
    psycopg = ctx.psycopg()
    with psycopg.connect(ctx.dsn("postgres"), autocommit=True) as conn:
        try:
            export("traces", "resourceSpans", "scopeSpans", {"spans": spans})
            export("logs", "resourceLogs", "scopeLogs", {"logRecords": logs})
            export("metrics", "resourceMetrics", "scopeMetrics", {"metrics": [{"name": "pool.used", "gauge": {
                "dataPoints": [{"timeUnixNano": str(start * 10**9), "asDouble": 50}]}}]})
            skill = "skills/serenedb-observability/references/"
            slower, own_time, _, lines, gauges = [
                conn.execute(block).fetchall() for block in sql_blocks(skill + "incident.md", {**window, "span": "GET /probe"})]
            shared = conn.execute(sql_blocks(skill + "incident.md", {**window, "span": "query"})[2]).fetchall()
            keys, usage, tools = [conn.execute(block).fetchall() for block in sql_blocks(skill + "llm-spans.md", window)]
            problem = expect_equal({
                "slower": {row[1]: (row[2], row[3], row[4] < row[5]) for row in slower if row[2]},
                "own time": (own_time[0][1], round(float(own_time[0][3]))),
                "shared": shared[0][:3],
                "logs": lines[0][:4],
                "gauges": [row[1:] for row in gauges],
                "keys": "gen_ai.tool.name" in [row[0] for row in keys],
                "usage": [tuple(map(int, row[2:])) for row in usage if row[1] == service],
                "tools": tools[0][2],
            }, {"slower": {"GET /probe": (30, 60, True), "query": (30, 60, True)}, "own time": ("query", 900),
                "shared": ("db.shard", "1", 30), "logs": (service, "ERROR", "pool exhausted", 20),
                "gauges": [("pool.used", 50.0)], "keys": True, "usage": [(1000, 40)], "tools": service})
            if problem:
                return problem
            conn.execute("""SELECT "timestamp", end_timestamp, service_name, span_name, span_kind, duration_ns, span_id,
                parent_span_id, status_code, status_message, span_attributes, resource_attributes, trace_id FROM otel_traces LIMIT 0""")
            conn.execute("""SELECT "timestamp", service_name, body, severity_text, severity_number, log_attributes,
                resource_attributes, trace_id, span_id FROM otel_logs LIMIT 0""")
            row = conn.execute("""SELECT string_agg(DISTINCT status_code, ',' ORDER BY status_code),
                count(span_attributes ->> 'http.route'), count(span_attributes -> 'http' ->> 'route'),
                ts_lexize('otel_body_dict', 'timeout OR refused') FROM otel_traces WHERE service_name = %s""", (service,)).fetchone()
            return (expect_equal(row, ("Error,Ok,Unset", 90, 0, ["timeout", "or", "refused"]))
                    or expect_error(lambda: conn.execute("SELECT 1 FROM otel_metrics"), "otel_metrics does not exist"))
        finally:
            for table in ("otel_traces", "otel_logs", "otel_metrics_gauge"):
                conn.execute(f"DELETE FROM {table} WHERE service_name = %s", (service,))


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


def shell_reviews_a_schema(ctx):
    out = shell(ctx, """CREATE TABLE p (id INT PRIMARY KEY, sku VARCHAR(5), name TEXT, emb FLOAT[]);
CREATE TEXT SEARCH DICTIONARY en AS split_text(case := 'lower');
CREATE INDEX p_idx ON p USING inverted (id, sku en, name en, emb);
INSERT INTO p VALUES (1, 'RS-100-BL', 'running shoes', [1, 0]), (2, 'RS-100-RD', 'red socks', [0, 1]);
EXPLAIN SELECT * FROM p_idx WHERE name @@ 'shoes' ORDER BY BM25(p_idx.tableoid) DESC;
SELECT 'found-' || id AS v FROM p_idx WHERE sku @@ 'RS-100-BL' ORDER BY id;
""", ":memory:")
    missing = [part for part in ("ORDER_BY", "IRESEARCH_SCAN", "found-1", "found-2") if part not in out]
    if missing:
        return f"the shell no longer shows {missing}: {out[:300]!r}"
    ddl, queries = sql_blocks("skills/serenedb-review/SKILL.md", {
        "table": "good", "code": "sku", "text": "name", "price": "price", "vector": "emb", "n": "2", "dict": "good_en",
        "index": "good_idx"})
    script = ddl + "INSERT INTO good SELECT i, 'RS-' || i, 'running shoes', i, [i, 1] FROM range(1, 5000) t(i);\n"
    for name, query, value in zip("abc", queries.splitlines(), ("'shoes'", "'RS-100'", "[1.5::DOUBLE, 0]")):
        script += f"PREPARE {name} AS {query}\nEXPLAIN EXECUTE {name}({value});\n"
    out = shell(ctx, script, ":memory:")
    served = [out.count(part) for part in ("Top: 20, optimized", "Top: 10", "Index Filter", "TOP_N", "Column Filter")]
    return expect_equal(served, [1, 1, 2, 0, 0])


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
    ("ai-requests", ai_requests,
     ["skills/serenedb-ai/SKILL.md"]),
    ("ai-failed-rows", ai_failed_rows,
     ["skills/serenedb-ai/SKILL.md"]),
    ("ai-arguments", ai_arguments,
     ["skills/serenedb-ai/SKILL.md", "skills/serenedb-ai/references/rag.md"]),
    ("psycopg-decimal-parameter-works", psycopg_decimal_parameter_works,
     ["skills/serenedb-apps/references/drivers.md"]),
    ("psycopg-untyped-null-in-values", psycopg_untyped_null_in_values,
     ["skills/serenedb-apps/SKILL.md", "skills/serenedb-apps/references/drivers.md"]),
    ("psycopg-float-list-is-double", psycopg_float_list_is_double,
     ["skills/serenedb-apps/SKILL.md", "skills/serenedb-search/references/vector-geo.md", "skills/serenedb-review/SKILL.md"]),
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
    ("ai-secrets-and-roles", ai_secrets_and_roles,
     ["skills/serenedb-ai/SKILL.md"]),
    ("rag-skeleton", rag_skeleton,
     ["skills/serenedb-ai/SKILL.md", "skills/serenedb-ai/references/rag.md", "skills/serenedb-search/SKILL.md",
      "skills/serenedb-review/SKILL.md"]),
    ("knn-shapes", knn_shapes,
     ["skills/serenedb-search/SKILL.md", "skills/serenedb-search/references/plan.md", "skills/serenedb-review/SKILL.md",
      "skills/serenedb-ai/SKILL.md", "skills/serenedb-ai/references/rag.md", "skills/serenedb-docs/references/errata.md"]),
    ("load-order", load_order,
     ["skills/serenedb-review/SKILL.md", "skills/serenedb-sql/references/performance.md",
      "skills/serenedb-docs/references/errata.md"]),
    ("http-login-schemes", http_login_schemes,
     ["skills/serenedb-docs/references/mcp.md", "skills/serenedb-setup/SKILL.md"]),
    ("mcp-tools", mcp_tools,
     ["skills/serenedb-docs/SKILL.md", "skills/serenedb-docs/references/tools.md", "skills/serenedb-docs/references/mcp.md",
      "skills/serenedb-docs/references/errata.md"]),
    ("otel-ingest", otel_ingest,
     ["skills/serenedb-observability/SKILL.md", "skills/serenedb-observability/references/incident.md"]),
    ("telemetry-skeletons", telemetry_skeletons,
     ["skills/serenedb-observability/SKILL.md", "skills/serenedb-observability/references/incident.md",
      "skills/serenedb-observability/references/llm-spans.md"]),
    ("es-api", es_api,
     ["skills/serenedb-search/references/elasticsearch.md"]),
    ("shell-and-psql-run-locally", shell_and_psql_run_locally,
     ["skills/serenedb-docs/SKILL.md", "skills/serenedb-docs/references/errata.md", "skills/serenedb-sql/SKILL.md"]),
    ("shell-reviews-a-schema", shell_reviews_a_schema,
     ["skills/serenedb-review/SKILL.md"]),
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
