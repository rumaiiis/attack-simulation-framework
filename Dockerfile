FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN pip install --no-cache-dir -e .

EXPOSE 8443

ENTRYPOINT ["attack-sim-server"]
CMD ["--demo", "--port", "8443"]
