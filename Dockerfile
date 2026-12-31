FROM python:3.11-slim

RUN useradd -m -u 1000 runner
WORKDIR /home/runner/app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=runner:runner . .
ENV PYTHONUNBUFFERED=1 HOME=/home/runner
RUN mkdir -p /home/runner/data && chown runner /home/runner/data
ENV BOARD_DB=/home/runner/data/board.sqlite3
USER runner
EXPOSE 7860
CMD ["uvicorn","main:app","--host","0.0.0.0","--port","7860"]
