#!/bin/sh
set -e

mkdir -p /data

cp -f /opt/app/server.py /opt/app/index.html /opt/app/wsgi.py /data/
cp -f /opt/app/manifest.webmanifest /opt/app/sw.js /opt/app/pwa.js /opt/app/pwa.css /opt/app/offline.html /opt/app/favicon.svg /data/
rm -rf /data/icons /data/vendor
cp -r /opt/app/icons /opt/app/vendor /data/

for f in task.json categories.json journal.json project.json passwords logs duty.json; do
  if [ ! -e "/data/$f" ] && [ -e "/opt/app/$f" ]; then
    cp "/opt/app/$f" "/data/$f"
  fi
done

mkdir -p /data/pictures
cd /data

exec gunicorn --bind 0.0.0.0:5000 --workers 1 --threads 8 --timeout 120 wsgi:app
