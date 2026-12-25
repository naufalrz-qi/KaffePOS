FROM python:3.14-slim

# ODBC Driver 18 dari repo resmi Microsoft (python:3.14-slim = Debian 13). Memasangnya berarti menyetujui lisensinya,
# jadi nilainya datang dari ACCEPT_EULA di deploy/.env, bukan ditulis di sini. libgssapi: dibutuhkan driver, tapi tidak
# tercatat sebagai dependensinya.
ARG ACCEPT_EULA
ADD --chmod=644 https://packages.microsoft.com/keys/microsoft-2025.asc /etc/apt/keyrings/microsoft.asc
RUN echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/microsoft.asc] https://packages.microsoft.com/debian/13/prod trixie main" \
        > /etc/apt/sources.list.d/microsoft.list \
    && apt-get update \
    && ACCEPT_EULA=$ACCEPT_EULA apt-get install -y --no-install-recommends msodbcsql18 libgssapi-krb5-2 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt constraints.txt ./
RUN pip install --no-cache-dir -r requirements.txt -c constraints.txt
COPY . .
USER nobody
ENV PYTHONUNBUFFERED=1

# Thread, bukan hanya proses: HP dengan sinyal jelek mengirim pelan, dan satu kiriman pelan tidak boleh menahan satu proses.
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py createcachetable && python manage.py clearsessions \
    && exec gunicorn kaffepos.wsgi -b 0.0.0.0:8000 -w 3 --threads 4 --worker-tmp-dir /dev/shm \
       --no-control-socket --access-logfile -"]
