FROM python:3.12-slim

WORKDIR /app

# Install dependencies first (cached layer) then copy the project.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Default: run the test suite. Override the command to evaluate a solution,
# e.g. docker run code-eval python -m src.cli evaluate examples/correct_solution.py \
#        --tests examples/sample_tests.json --format md --output report.md
CMD ["python", "-m", "pytest", "-q"]
