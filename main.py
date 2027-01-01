import os
import uuid

from dotenv import load_dotenv
from openai import AsyncOpenAI
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from browser_use import Agent, Browser, ChatOpenAI
from browser_use.llm import compatible_profile

load_dotenv()


class GoChatOpenAI(ChatOpenAI):
    """ChatOpenAI that talks to the OpenCode Go endpoint (requires a stable session header)."""

    def __init__(self, model: str, *, api_key: str, base_url: str, session_id: str | None = None, **kwargs):
        super().__init__(model=model, api_key=api_key, base_url=base_url, **kwargs)
        self.session_id = session_id or f"ses_{uuid.uuid4().hex}"

    def pydantic_model(self):
        client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            default_headers={"x-opencode-session": self.session_id},
        )
        provider = OpenAIProvider(openai_client=client)
        return OpenAIChatModel(self.model, provider=provider, profile=compatible_profile())


llm = GoChatOpenAI(
    model="deepseek-v4.1-flash",
    base_url="https://opencode.ai/inference/go/openai/v1",
    api_key=os.environ["OPENCODE_API_KEY"],
)

agent = Agent(
    task="从 https://video.ainunu.org 获取最新电影",
    llm=llm,
    browser=Browser("chromium"),
)

result = agent.run_sync()
print(result.final_result())
