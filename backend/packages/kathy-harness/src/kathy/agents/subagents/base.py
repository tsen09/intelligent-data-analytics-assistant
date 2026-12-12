"""Common synchronous LangChain runtime for Kathy specialists."""

import logging
from abc import ABC, abstractmethod
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from langchain.agents import create_agent
from langchain.agents.middleware import AgentMiddleware
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool

logger = logging.getLogger(__name__)


class BaseSubAgent(ABC):
    """Build once per trusted configuration. Each call starts a fresh conversation."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Stable agent identifier. Subclasses may supply a class attribute."""

    def __init__(
        self,
        *,
        model: BaseChatModel,
        system_prompt: str,
        memory: Sequence[str | Path] = (),
        skills: Sequence[str | Path] = (),
        tools: Sequence[BaseTool] = (),
        middleware: Sequence[AgentMiddleware] = (),
        recursion_limit: int = 20,
    ) -> None:
        if not self.name.strip() or not system_prompt.strip():
            raise ValueError("Agent name and system prompt are required")
        if type(recursion_limit) is not int or recursion_limit < 2:
            raise ValueError("recursion_limit must be an integer >= 2")
        if len({tool.name for tool in tools}) != len(tools):
            raise ValueError("Duplicate tool names")
        self._limit = recursion_limit
        self._model = model
        self._tools = tuple(tools)
        self._middleware = tuple(middleware)
        self._memory = self._load_memory(memory)
        self._skills = self._load_skills(skills)
        self._system_prompt = self._build_system_prompt(system_prompt)
        self._agent = create_agent(
            name=self.name,
            model=model,
            system_prompt=self._system_prompt,
            tools=list(self._tools),
            middleware=list(self._middleware),
        )
        logger.info(
            "subagent.initialized",
            extra={
                "agent": self.name,
                "tool_count": len(self._tools),
                "memory_count": len(self._memory),
                "skill_count": len(self._skills),
            },
        )

    @staticmethod
    def _read_instruction(path: Path) -> str:
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            raise ValueError(f"Empty instruction file: {path}")
        return text

    @classmethod
    def _load_memory(cls, paths: Sequence[str | Path]) -> list[str]:
        """Load trusted instruction files once at construction."""
        if isinstance(paths, (str, Path)):
            raise TypeError("memory must be a sequence of paths")
        return [
            cls._read_instruction(Path(path).resolve(strict=True)) for path in paths
        ]

    @classmethod
    def _load_skills(cls, directories: Sequence[str | Path]) -> dict[str, str]:
        """Load one level of named skill directories in deterministic order."""
        if isinstance(directories, (str, Path)):
            raise TypeError("skills must be a sequence of directories")
        skills: dict[str, str] = {}
        for directory in directories:
            root = Path(directory).resolve(strict=True)
            if not root.is_dir():
                raise NotADirectoryError(root)
            for path in sorted(root.glob("*/SKILL.md")):
                name = path.parent.name
                if name in skills:
                    raise ValueError(f"Duplicate skill: {name}")
                if not path.resolve(strict=True).is_relative_to(root):
                    raise ValueError("Skill file outside configured directory")
                skills[name] = cls._read_instruction(path)
        return skills

    def _build_system_prompt(self, system_prompt: str) -> str:
        sections = [system_prompt.strip()]
        if self._memory:
            sections.extend(["# Agent Instructions", *self._memory])
        if self._skills:
            sections.append("# Specialized Skills")
            sections.extend(
                f"## Skill: {name}\n\n{text}" for name, text in self._skills.items()
            )
        return "\n\n".join(sections)

    @contextmanager
    def _run(self, operation: str, question: str) -> Iterator[RunnableConfig]:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("A non-empty question is required")
        run_id = uuid4()
        started = perf_counter()
        fields = {"agent": self.name, "operation": operation, "run_id": str(run_id)}
        logger.info("subagent.started", extra=fields)
        status = "cancelled"
        try:
            yield RunnableConfig(
                run_name=self.name, run_id=run_id, recursion_limit=self._limit
            )
            status = "completed"
        except Exception as exc:
            status = "failed"
            fields["error_type"] = type(exc).__name__
            raise
        finally:
            fields["elapsed_ms"] = round(1000 * (perf_counter() - started), 2)
            level = logging.ERROR if status == "failed" else logging.INFO
            logger.log(level, "subagent.%s", status, extra=fields)

    def invoke(self, question: str) -> str:
        """Return final assistant text. Propagate model and runtime failures."""
        with self._run("invoke", question) as config:
            state = self._agent.invoke(
                {"messages": [HumanMessage(content=question)]}, config=config
            )
            answer = state["messages"][-1]
            if (
                not isinstance(answer, AIMessage)
                or answer.tool_calls
                or not answer.text.strip()
            ):
                raise RuntimeError("Agent did not produce a final text answer")
            return str(answer.text)

    def stream(self, question: str) -> Iterator[str]:
        """Yield visible model text, including any pre-tool narration.

        Never replay a partial stream automatically. Close the iterator on disconnect.
        """
        with self._run("stream", question) as config:
            events = self._agent.stream(
                {"messages": [HumanMessage(content=question)]},
                config=config,
                stream_mode=["messages", "updates"],
                version="v1",
            )
            final_text = False
            try:
                for mode, data in events:
                    if mode == "messages":
                        chunk, metadata = data
                        if (
                            metadata.get("langgraph_node") == "model"
                            and isinstance(chunk, AIMessage)
                            and chunk.text
                        ):
                            yield str(chunk.text)
                    else:
                        update = data.get("model") or {}
                        messages = update.get("messages") or []
                        if messages:
                            last = messages[-1]
                            final_text = (
                                isinstance(last, AIMessage)
                                and not last.tool_calls
                                and bool(last.text.strip())
                            )
                if not final_text:
                    raise RuntimeError("Agent did not produce a final text answer")
            finally:
                events.close()
