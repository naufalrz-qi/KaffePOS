#!/bin/bash
# Isi service `backup` (docker-compose.yml). Dari folder deploy/:
#   docker compose exec backup bash /backup.sh                     backup sekarang
#   docker compose exec backup bash /backup.sh restore NAMA_FILE   pulihkan backup/NAMA_FILE (langkah lengkap di README.md)
set -euo pipefail

# SQL Server menulis & membaca di volumenya sendiri, bukan langsung di /backup: di Docker Desktop (Windows) itu gagal.
work=/var/opt/mssql/backup

sql() { /opt/mssql-tools18/bin/sqlcmd -C -b -S db -U sa -Q "$1"; }  # password dari SQLCMDPASSWORD

backup() {
    name=kaffepos-$(date +%Y%m%d-%H%M%S).bak
    file=$work/$name
    trap 'rm -f "$file" "/backup/$name.tmp"' EXIT  # juga saat gagal: jangan sisakan file besar setiap kali dicoba
    sql "BACKUP DATABASE kaffepos TO DISK = '$file' WITH CHECKSUM"
    # Backup yang belum pernah dipulihkan belum tentu bisa dipakai, jadi selalu dicoba di database terpisah.
    sql "RESTORE DATABASE kaffepos_ujirestore FROM DISK = '$file' WITH REPLACE, CHECKSUM,
         MOVE 'kaffepos' TO '/var/opt/mssql/data/kaffepos_ujirestore.mdf',
         MOVE 'kaffepos_log' TO '/var/opt/mssql/data/kaffepos_ujirestore.ldf'"
    sql "DBCC CHECKDB (kaffepos_ujirestore) WITH NO_INFOMSGS"
    sql "DROP DATABASE kaffepos_ujirestore"
    gzip -c "$file" > "/backup/$name.tmp"  # edisi Express tidak bisa mengompres backup sendiri
    mv "/backup/$name.tmp" "/backup/$name.gz"
    find /backup -maxdepth 1 -name 'kaffepos-*.bak.gz' -mtime +7 -delete
}

send() {
    if [ -n "$BACKUP_REMOTE" ]; then
        rclone copy /backup "$BACKUP_REMOTE" --include '/kaffepos-*.bak.gz'  # hanya yang belum ada di sana
        rclone delete "$BACKUP_REMOTE" --include 'kaffepos-*.bak.gz' --min-age 30d
    else
        echo "PERINGATAN: BACKUP_REMOTE kosong. Kalau server ini rusak atau hilang, backup-nya ikut hilang."
    fi
    if [ -n "$BACKUP_PING_URL" ]; then wget -qO /dev/null "$BACKUP_PING_URL"; fi
    echo "BACKUP OK: $(ls /backup | grep '^kaffepos-.*gz$' | tail -1)"
}

restore() {
    source=$work/pulihkan.bak
    trap 'rm -f "$source"' EXIT
    gunzip -c "/backup/$1" > "$source"
    bash "$0" backup || echo "Isi database sekarang tidak bisa di-backup (mungkin memang rusak). Pemulihan tetap lanjut."
    sql "RESTORE DATABASE kaffepos FROM DISK = '$source' WITH REPLACE, CHECKSUM"
    echo "RESTORE OK. Lanjutkan langkah berikutnya di README.md."
}

# Satu per satu: backup otomatis dan restore manual yang jalan bareng saling menggagalkan.
if [ "${1:-}" != loop ] && [ -z "${LOCKED:-}" ]; then LOCKED=1 exec flock /tmp/backup.lock bash "$0" "$@"; fi

install -d -o mssql "$work"
case ${1:-} in
    "") backup; send ;;
    backup) backup ;;
    send) send ;;
    restore) restore "$2" ;;
    loop)
        finished=
        while true; do
            # Sekali sehari mulai jam 02:00. Kalau server mati jam segitu: begitu menyala. Kalau gagal, mis. internet
            # putus: dicoba lagi 10 menit kemudian, tanpa membuat backup kedua.
            today=/backup/kaffepos-$(date +%Y%m%d)
            if (( 10#$(date +%H) >= 2 )) && [ "$finished" != "$today" ]; then
                { compgen -G "$today-*.bak.gz" > /dev/null || bash "$0" backup; } && bash "$0" send && finished=$today \
                    || echo "BACKUP GAGAL, dicoba lagi 10 menit lagi."
            fi
            sleep 600
        done ;;
esac
