FROM python:3.10

RUN useradd discordmusic

RUN apt-get update && apt-get install -y ffmpeg
RUN apt-get clean

COPY requirements.txt /
RUN pip install --no-cache-dir -r /requirements.txt

USER discordmusic
WORKDIR /app

COPY main.py main.py

CMD ["python", "main.py"]