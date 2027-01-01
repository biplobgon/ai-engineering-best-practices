"""Regression tests for SDK imports, tracing and duplicate eval definitions."""

from unittest.mock import AsyncMock, Mock, patch

import pytest

from core import eval as evaluation
from core import telemetry
from core.config import Settings
from core.schemas import EvalScore


def test_otlp_default_and_configured_endpoint():
    assert Settings().OTEL_EXPORTER_OTLP_ENDPOINT == "http://localhost:4317"
    configured = Settings(
        ENABLE_TRACING=True, OTEL_EXPORTER_OTLP_ENDPOINT="https://collector.example:4317"
    )
    with (
        patch.object(telemetry, "_tracer", None),
        patch.object(telemetry, "get_settings", return_value=configured),
        patch.object(telemetry, "TracerProvider"),
        patch.object(telemetry, "OTLPSpanExporter") as exporter,
        patch.object(telemetry, "BatchSpanProcessor"),
        patch.object(telemetry.trace, "set_tracer_provider"),
        patch.object(telemetry.trace, "get_tracer", return_value=Mock()),
    ):
        telemetry._get_tracer()
        exporter.assert_called_once_with(endpoint="https://collector.example:4317")


@pytest.mark.asyncio
async def test_traced_sync_and_async_preserve_result():
    from opentelemetry.trace import NoOpTracerProvider

    tracer = NoOpTracerProvider().get_tracer("ci")
    with patch.object(telemetry, "_get_tracer", return_value=tracer):

        @telemetry.traced("sync")
        def double(value):
            return value * 2

        @telemetry.traced("async")
        async def square(value):
            return value**2

        assert double(3) == 6
        assert await square(3) == 9


@pytest.mark.asyncio
async def test_eval_helpers_use_judge_not_placeholder():
    with patch.object(
        evaluation,
        "judge",
        new_callable=AsyncMock,
        return_value=EvalScore(score=0.7, reasoning="synthetic"),
    ) as judge:
        assert await evaluation.faithfulness("answer", "context") == 0.7
        assert await evaluation.answer_relevancy("answer", "query") == 0.7
        assert await evaluation.context_precision("answer", ["context"]) == 0.7
        assert judge.await_count == 3
