"""Browser Use adapter. Keeps Qt and UI concerns out of the agent layer."""

from __future__ import annotations

import uuid
from typing import Callable

from browser_use import Agent, Browser, ChatOpenAI
from browser_use.llm import compatible_profile
from openai import AsyncOpenAI
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from browser_agent.config import AppConfig


class GoChatOpenAI(ChatOpenAI):
    """``ChatOpenAI`` wired for the OpenCode Go inference endpoint.

    The Go endpoint rejects requests without a stable ``x-opencode-session``
    header, and Browser Use's stock ``ChatOpenAI`` does not expose extra headers.
    """

    def __init__(
        self,
        model: str,
        *,
        api_key: str,
        base_url: str,
        session_id: str | None = None,
    ) -> None:
        super().__init__(model=model, api_key=api_key, base_url=base_url)
        self.session_id = session_id or f"ses_{uuid.uuid4().hex}"

    def pydantic_model(self):
        client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            default_headers={"x-opencode-session": self.session_id},
        )
        provider = OpenAIProvider(openai_client=client)
        return OpenAIChatModel(
            self.model, provider=provider, profile=compatible_profile()
        )


class AgentService:
    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def build_llm(self) -> ChatOpenAI:
        if not self.config.api_key:
            raise RuntimeError(
                "未配置 API Key。请先到「模型配置」中填写 OPENCODE_API_KEY。"
            )
        if self.config.is_go_endpoint:
            return GoChatOpenAI(
                model=self.config.model,
                base_url=self.config.base_url,
                api_key=self.config.api_key,
            )
        return ChatOpenAI(
            model=self.config.model,
            api_key=self.config.api_key,
            base_url=self.config.base_url,
        )

    async def run(self, task: str, log: Callable[[str], None] | None = None) -> str:
        def emit(message: str) -> None:
            if log:
                log(message)

        llm = self.build_llm()
        browser = Browser("chromium", headless=self.config.headless)
        agent = Agent(task=task, llm=llm, browser=browser)

        emit(
            f"模型 {self.config.model} · 最大步数 {self.config.max_steps} · "
            f"{'无头模式' if self.config.headless else '显示浏览器窗口'}"
        )
        emit("正在启动本地 Chromium 浏览器…")
        try:
            history = await agent.run(max_steps=self.config.max_steps)
            result = history.final_result()
            return result or "（Agent 未返回最终结果）"
        finally:
            close = getattr(agent, "close", None)
            if close:
                try:
                    await close()
                except Exception:
                    pass
