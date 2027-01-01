# SDK smoke image, not an application server.
FROM python:3.12-slim
WORKDIR /opt/ai-engineering
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 ENABLE_TRACING=false
COPY pyproject.toml README.md LICENSE ./
COPY core ./core
RUN python -m pip install --no-cache-dir .
# -I verifies the installed package, rather than importing from the source tree.
CMD ["python", "-I", "-c", "from core.config import Settings; from core.telemetry import traced; from core.prompts import PromptRegistry; print('Core SDK imports OK')"]
