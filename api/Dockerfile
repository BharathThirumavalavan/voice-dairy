FROM python:3.11-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Bake the fallback speech model into the image so the app works offline with no keys.
ARG WHISPER_MODEL=small
ENV WHISPER_MODEL=${WHISPER_MODEL}
RUN python -c "from faster_whisper import WhisperModel; WhisperModel('${WHISPER_MODEL}', device='cpu', compute_type='int8', download_root='/models')"
# Place names for where memories were recorded (places.py): GeoNames cities1000, CC-BY 4.0 (geonames.org). Baked in so a
# location is named offline and never sent to a third party.
COPY places.py .
RUN python -c "import urllib.request,zipfile,io; zipfile.ZipFile(io.BytesIO(urllib.request.urlopen('https://download.geonames.org/export/dump/cities1000.zip', timeout=120).read())).extract('cities1000.txt', '/tmp')" \
    && mkdir -p /data && python places.py /tmp/cities1000.txt /data/places.tsv && rm /tmp/cities1000.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
