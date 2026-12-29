#!/bin/bash
# ns.sh WORK HOME cmd...  the trial sees WORK as /home/user/project and HOME as /home/user; other project paths and /tmp are hidden
exec unshare -m --propagation private bash -c '
set -e
W=$1; H=$2; shift 2
mkdir -p /mnt/w /mnt/h; mount --bind "$W" /mnt/w; mount --bind "$H" /mnt/h
mount -t tmpfs tmpfs /home/user; mount -t tmpfs tmpfs /tmp; chmod 1777 /tmp
mount --bind /mnt/h /home/user; mkdir -p /home/user/project; mount --bind /mnt/w /home/user/project
umount /mnt/w /mnt/h
for d in projects skills backups plugins; do [ -d /root/.claude/$d ] && mount -t tmpfs tmpfs /root/.claude/$d; done
cd /home/user/project
exec env -u GH_TOKEN -u GITHUB_TOKEN -u CLOUDSDK_AUTH_ACCESS_TOKEN -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY -u CLAUDE_CODE_SYNC_SKILLS -u CLAUDE_CODE_SYNC_PLUGINS HOME=/home/user CLAUDE_CONFIG_DIR=/home/user/.claude PYTHONDONTWRITEBYTECODE=1 GIT_AUTHOR_NAME=Dev GIT_AUTHOR_EMAIL=dev@example.invalid GIT_COMMITTER_NAME=Dev GIT_COMMITTER_EMAIL=dev@example.invalid "$@"' _ "$@"
