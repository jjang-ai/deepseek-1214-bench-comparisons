from __future__ import annotations

import json
import shlex
from pathlib import Path
from typing import Annotated, override

from pydantic import Field

from harbor.agents.agent_auth_resolution import ModelConnectionSpec
from harbor.agents.capabilities import AgentCapabilities
from harbor.agents.installed.base import BaseInstalledAgent, with_prompt_template
from harbor.agents.options import Cli, InstalledAgentOptions
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext
from harbor.models.model_api_format import ModelApiFormat


class DSHOptions(InstalledAgentOptions):
    base_url: Annotated[str | None, Cli("--base-url")] = Field(default=None)
    reasoning_effort: Annotated[str, Cli("--reasoning-effort")] = Field(default="high")
    max_tokens: Annotated[int, Cli("--max-tokens")] = Field(default=49152)


class DSHAgent(BaseInstalledAgent):
    """Official DeepSeek Harness (dsh sdk-minimal) offline Harbor installed agent."""

    capabilities = AgentCapabilities(base_url=True, reasoning_effort=True, resume=False)
    MODEL_CONNECTION = ModelConnectionSpec(
        supported_api_formats=[
            ModelApiFormat.ANTHROPIC_MESSAGES,
            ModelApiFormat.OPENAI_CHAT_COMPLETIONS,
        ],
    )
    options_model = DSHOptions

    @classmethod
    @override
    def check_model_credentials(cls, connection, *, kwargs, env, explicit_env=None):
        return

    @staticmethod
    @override
    def name() -> str:
        return "deepseek-harness"

    @override
    def get_version_command(self) -> str | None:
        return "test -x /usr/local/bin/deepseek-harness-sdk-runtime-linux-x64.real && test -x /opt/dsh_libs/ld-linux-x86-64.so.2 && test -x /usr/local/bin/dsh_run_task_bin && echo 0.3.0rc2-portable"

    @override
    def parse_version(self, stdout: str) -> str:
        return stdout.strip() or "0.3.0rc2"

    @override
    async def install(self, environment: BaseEnvironment) -> None:
        if await self.is_requested_version_installed(environment):
            return
        await environment.upload_file(
            Path("<EVAL_ROOT>/bin/deepseek-harness-sdk-runtime-linux-x64"),
            "/usr/local/bin/deepseek-harness-sdk-runtime-linux-x64.real",
        )
        for fn in (
            "deepseek-harness-sdk-runtime-linux-x64-rg",
            "dsh_cordis_patch.yml",
            "dsh_run_task.py",
            "dsh_run_task_bin",
        ):
            await environment.upload_file(Path(f"<EVAL_ROOT>/bin/{fn}"), f"/usr/local/bin/{fn}")
        await environment.upload_file(Path("<EVAL_ROOT>/bin/dsh_libs.tar.gz"), "/tmp/dsh_libs.tar.gz")
        await self.exec_as_root(
            environment,
            command=(
                "mkdir -p /opt && tar -xzf /tmp/dsh_libs.tar.gz -C /opt && rm -f /tmp/dsh_libs.tar.gz && "
                "chmod 0755 /opt/dsh_libs/ld-linux-x86-64.so.2 /usr/local/bin/deepseek-harness-sdk-runtime-linux-x64.real "
                "/usr/local/bin/deepseek-harness-sdk-runtime-linux-x64-rg "
                "/usr/local/bin/dsh_run_task.py /usr/local/bin/dsh_run_task_bin && "
                "chmod 0644 /usr/local/bin/dsh_cordis_patch.yml && "
                "ln -sf /usr/local/bin/deepseek-harness-sdk-runtime-linux-x64-rg /usr/local/bin/deepseek-harness-sdk-runtime-linux-x64.real-rg && "
                "printf '#!/bin/sh\nexec /opt/dsh_libs/ld-linux-x86-64.so.2 --argv0 /usr/local/bin/deepseek-harness-sdk-runtime-linux-x64 --library-path /opt/dsh_libs /usr/local/bin/deepseek-harness-sdk-runtime-linux-x64.real \"$@\"\n' "
                "> /usr/local/bin/deepseek-harness-sdk-runtime-linux-x64 && "
                "chmod 0755 /usr/local/bin/deepseek-harness-sdk-runtime-linux-x64"
            ),
        )

    @override
    def populate_context_post_run(self, context: AgentContext) -> None:
        ev_file = self.logs_dir / "dsh_events.jsonl"
        in_tok = 0
        out_tok = 0
        if ev_file.exists():
            for line in ev_file.read_text(errors="ignore").splitlines():
                try:
                    m = json.loads(line)
                    ev = (m.get("params") or {}).get("event") or {}
                    ev_t = str(ev.get("type") or "")
                    data = ev.get("data") or {}
                    if ev_t in ("assistant/message", "turn/end", "llm/response", "usage"):
                        u = (
                            (data.get("message") or {}).get("usage")
                            or data.get("usage")
                            or (data.get("reason") or {}).get("usage")
                            or {}
                        )
                        in_tok += int(u.get("inputTokens") or u.get("input_tokens") or u.get("prompt_tokens") or 0)
                        out_tok += int(u.get("outputTokens") or u.get("output_tokens") or u.get("completion_tokens") or 0)
                except Exception:
                    pass
        if not out_tok:
            sdir = self.logs_dir / "dsh_sessions"
            if sdir.exists():
                for sf in sdir.rglob("*.jsonl"):
                    for line in sf.read_text(errors="ignore").splitlines():
                        try:
                            d = json.loads(line)
                            u = d.get("usage") or (d.get("message") or {}).get("usage") or {}
                            in_tok += int(u.get("inputTokens") or u.get("input_tokens") or 0)
                            out_tok += int(u.get("outputTokens") or u.get("output_tokens") or 0)
                        except Exception:
                            pass
        if in_tok:
            context.n_input_tokens = in_tok
        if out_tok:
            context.n_output_tokens = out_tok

    @override
    @with_prompt_template
    async def run(
        self,
        instruction: str,
        environment: BaseEnvironment,
        context: AgentContext,
    ) -> None:
        opts = getattr(self, "options", None)
        base_url = (
            getattr(opts, "base_url", None)
            or (self._flag_kwargs or {}).get("base_url")
            or self.model_connection.execution_base_url
            or "<LOCAL_ENDPOINT>"
        )
        effort = getattr(opts, "reasoning_effort", None) or (self._flag_kwargs or {}).get("reasoning_effort") or "high"
        max_tok = getattr(opts, "max_tokens", None) or (self._flag_kwargs or {}).get("max_tokens") or 49152
        model_slug = (self.model_name or "DeepSeek-V4.1-Flash-1214").split("/", 1)[-1]

        await self.exec_as_agent(
            environment,
            command=(
                "set -euo pipefail; "
                "PYBIN=$(command -v python3 || command -v python || true); "
                "if [ -x /usr/local/bin/dsh_run_task_bin ]; then RUN_CMD=\"/usr/local/bin/dsh_run_task_bin\"; "
                "elif [ -n \"$PYBIN\" ]; then RUN_CMD=\"$PYBIN /usr/local/bin/dsh_run_task.py\"; "
                "else echo \"NO DSH RUNNER IN CONTAINER\" >&2; exit 1; fi; "
                f"echo \"[DSHAgent] base_url={base_url} effort={effort} max_tok={int(max_tok)} runner=$RUN_CMD\" | tee /logs/agent/dsh_stdout.txt; "
                "$RUN_CMD "
                "--cwd \"$(pwd)\" "
                f"--base-url {shlex.quote(base_url)} "
                f"--model {shlex.quote(model_slug)} "
                f"--reasoning-effort {shlex.quote(effort)} "
                f"--max-tokens {int(max_tok)} "
                "--log-out /logs/agent/dsh_events.jsonl "
                "2>&1 | tee -a /logs/agent/dsh_stdout.txt"
            ),
            env={"DSH_INSTRUCTION": instruction},
        )
