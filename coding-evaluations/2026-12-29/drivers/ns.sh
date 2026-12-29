#!/bin/bash
# usage: ns.sh WORK HOME cmd...   hides the source repo, scratchpad, host skills and transcripts from the trial
exec unshare -m --propagation private bash -c '
set -e
W=$1; H=$2; shift 2
mkdir -p /mnt/w /mnt/h; mount --bind "$W" /mnt/w; mount --bind "$H" /mnt/h
mount -t tmpfs tmpfs /home/user; mount -t tmpfs tmpfs /tmp
mount --bind /mnt/h /home/user; mkdir -p /home/user/project; mount --bind /mnt/w /home/user/project
umount /mnt/w /mnt/h
for d in projects skills backups plugins; do [ -d /root/.claude/$d ] && mount -t tmpfs tmpfs /root/.claude/$d; done
cd /home/user/project
exec env -u GH_TOKEN -u GITHUB_TOKEN -u CLOUDSDK_AUTH_ACCESS_TOKEN -u CLAUDE_CODE_MESSAGING_SOCKET -u CLAUDE_CODE_MESSAGING_TOKEN -u CLAUDE_CODE_SYNC_SKILLS -u CLAUDE_CODE_SYNC_PLUGINS HOME=/home/user CLAUDE_CONFIG_DIR=/home/user/.claude "$@"' _ "$@"
