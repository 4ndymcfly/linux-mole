#!/bin/bash
# Fills a DISPOSABLE Ubuntu (root, systemd, Docker) with sample data and saves what
# LinuxMole prints there, for tools/shots.py. Never run it on a machine you care about.
#   tools/demo.sh /path/to/lm OUTPUT_DIR
[ -n "$2" ] && [ "$(id -u)" = 0 ] || { echo "usage (root, disposable machine only): $0 LM OUTPUT_DIR"; exit 1; }
LM=$1 OUT=$2; mkdir -p "$OUT"

docker pull -q alpine:3.20 >/dev/null; docker pull -q busybox:latest >/dev/null
mk() { d=$(mktemp -d); head -c $2 /dev/urandom > $d/data; echo -e "FROM alpine:3.20\nCOPY data /data" > $d/Dockerfile; DOCKER_BUILDKIT=0 docker build -q -t $1 $d >/dev/null 2>&1; }
mk shop-api:1.4 400M; mk shop-api:1.5 420M; mk shop-api:1.5 440M; mk shop-web:2.0 300M; mk old-report:0.9 600M
docker run -d --network none --name shop-api shop-api:1.5 sh -c 'yes "GET /health 200" | head -c 30000000; sleep 1d' >/dev/null
docker run -d --network none --name shop-web shop-web:2.0 sleep 1d >/dev/null
docker run --network none --name migrate-1 busybox true; docker run --network none --name backup-test busybox false; docker volume create old-db >/dev/null
mkdir -p ~/Projects/{shop-web/node_modules/x,shop-api/target,"notes [old]/venv"} ~/Downloads ~/.cache/pip
head -c 90M /dev/zero > ~/Projects/shop-web/node_modules/x/a; head -c 200M /dev/zero > ~/Projects/shop-api/target/b; head -c 35M /dev/zero > ~/Projects/"notes [old]"/venv/c
head -c 70M /dev/zero > ~/Downloads/editor_1.92.deb; head -c 20M /dev/zero > ~/.cache/pip/p
for i in 2 3; do head -c 38M /dev/zero > /var/log/syslog.$i.gz; touch -d '20 days ago' /var/log/syslog.$i.gz; done
docker run -d --network none --name shop-worker shop-web:2.0 sh -c 'while :; do :; done' >/dev/null
(head -c 1300M /dev/zero; sleep 1d) 2>/dev/null | tail >/dev/null 2>&1 &
printf '[Service]\nExecStart=/bin/false\n' > /etc/systemd/system/nightly-report.service; systemctl daemon-reload; systemctl start nightly-report
apt-get install -y cowsay figlet >/dev/null 2>&1; apt-mark auto cowsay figlet >/dev/null
sleep 3
export FORCE_COLOR=1 COLORTERM=truecolor TERM=xterm-256color COLUMNS=94
clean() { sed -E $'s/\033\\[\\?25[lh]//g; s/\r//g; s/\033\\[[0-9]*[AK]//g; s/\033\\[2J//g; s/\033\\[H//g'; }
printf '0\n' | "$LM" | clean > "$OUT/menu.ans"
"$LM" status system | clean > "$OUT/status.ans"
"$LM" status docker | clean > "$OUT/docker.ans"
"$LM" clean docker --dry-run --containers --images unused | clean > "$OUT/clean.ans"
"$LM" purge --dry-run | clean > "$OUT/purge.ans"
