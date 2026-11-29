FROM python:3.13-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p outputs
CMD ["python","-m","app.run","--architecture","sample_documents/solution_architecture.md","--standards","sample_documents/best_practices.md","--skip-mermaid-render"]
