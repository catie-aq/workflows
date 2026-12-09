# Test service of pipeline-python-service-trunk: built by the tests, never run.
FROM python:3.12-slim
WORKDIR /app
COPY src/ src/
CMD ["python", "-c", "import sys; sys.path.insert(0, 'src'); from fixture_uv import add; print(add(1, 2))"]
