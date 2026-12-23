FROM python:3.14-alpine
RUN pip install --no-cache-dir pytest==9.0.2 requests==2.32.5 websocket-client==1.9.0
WORKDIR /project
ENV PYTHONDONTWRITEBYTECODE=1
ENTRYPOINT ["pytest", "-p", "no:cacheprovider", "--durations=5"]
