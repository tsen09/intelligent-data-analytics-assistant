import json
import logging
import sqlite3
from contextlib import closing

import pytest
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

from subagent.text_to_sql.agent import TextToSQLAgent, _sqlite_tools


class ScriptedModel(BaseChatModel):
    @property
    def _llm_type(self):
        return "scripted"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, **kwargs):
        results = [m for m in messages if isinstance(m, ToolMessage)]
        if not results:
            msg = AIMessage(
                content="",
                tool_calls=[{"name": "describe_schema", "args": {}, "id": "s"}],
            )
        elif len(results) == 1:
            assert "Invoice" in results[0].content
            msg = AIMessage(
                content="",
                tool_calls=[
                    {
                        "name": "run_query",
                        "args": {"sql": "select sum(amount) from Invoice"},
                        "id": "q",
                    }
                ],
            )
        else:
            total = json.loads(results[-1].content)["rows"][0][0]
            msg = AIMessage(content=f"Total {total}")
        return ChatResult(generations=[ChatGeneration(message=msg)])


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "demo.db"
    with closing(sqlite3.connect(path)) as conn:
        conn.executescript("""
        create table Invoice(amount integer);
        insert into Invoice values(10),(15);
        create table Private(secret text);
        insert into Private values('hidden');
        """)
    return path


def test_agent(db, caplog):
    caplog.set_level(logging.INFO)
    agent = TextToSQLAgent(
        model=ScriptedModel(), db_path=db, allowed_tables=["Invoice"]
    )
    assert agent.invoke("sensitive question") == "Total 25"
    assert "".join(agent.stream("sensitive question")) == "Total 25"
    assert "sensitive question" not in caplog.text
    assert "subagent.completed" in caplog.text
    with pytest.raises(ValueError):
        agent.invoke(" ")
    with pytest.raises(ValueError):
        list(agent.stream(" "))


@pytest.mark.parametrize(
    "sql",
    [
        "delete from Invoice",
        "select * from Private",
        "select count(*) from Private",
        "pragma table_list",
        "attach ':memory:' as other",
        "select * from sqlite_master",
        "select 1; select 2",
        "select load_extension('x')",
    ],
)
def test_denied(db, sql):
    _, query = _sqlite_tools(db, ["Invoice"], 1)
    assert "error" in json.loads(query.invoke({"sql": sql}))


def test_limits(db):
    schema, query = _sqlite_tools(db, ["Invoice"], 1)
    assert "Private" not in schema.invoke({})
    assert json.loads(query.invoke({"sql": "select count(*) from Invoice"}))[
        "rows"
    ] == [[2]]
    assert json.loads(query.invoke({"sql": "select * from Invoice"}))["truncated"]
    with pytest.raises(ValueError):
        _sqlite_tools(db, [], 1)
    with pytest.raises(ValueError):
        _sqlite_tools(db, ["unknown"], 1)


class TokenModel(ScriptedModel):
    def _stream(self, messages, **kwargs):
        from langchain_core.messages import AIMessageChunk
        from langchain_core.outputs import ChatGenerationChunk

        for text in ("Hello", " world"):
            yield ChatGenerationChunk(message=AIMessageChunk(content=text))


def test_tokens_and_cancel(db, caplog):
    caplog.set_level(logging.INFO)
    agent = TextToSQLAgent(model=TokenModel(), db_path=db, allowed_tables=["Invoice"])
    assert list(agent.stream("hello")) == ["Hello", " world"]
    with closing(agent.stream("stop")) as stream:
        assert next(stream) == "Hello"
    assert "subagent.cancelled" in caplog.text


class BrokenModel(ScriptedModel):
    def _generate(self, messages, **kwargs):
        raise TimeoutError("private diagnostic")


@pytest.mark.parametrize("operation", ["invoke", "stream"])
def test_error(db, caplog, operation):
    agent = TextToSQLAgent(model=BrokenModel(), db_path=db, allowed_tables=["Invoice"])
    with pytest.raises(TimeoutError):
        list(getattr(agent, operation)("hello"))
    assert "subagent.failed" in caplog.text
    assert "private diagnostic" not in caplog.text
