# VPS deployment

Runs the collector on Ubuntu as the `ubuntu` user, from `/home/ubuntu/nbri-rainfall`,
every 5 minutes. Data is written and committed locally; the push is enabled only when
`origin` is an SSH remote backed by a deploy key.

## Install

```bash
sudo cp deploy/nbri-rainfall.service deploy/nbri-rainfall.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now nbri-rainfall.timer
```

## Push to GitHub

```bash
ssh-keygen -t ed25519 -f ~/.ssh/nbri_deploy -N "" -C "nbri-rainfall@$(hostname)"
cat ~/.ssh/nbri_deploy.pub        # add as a deploy key with write access
ssh -o IdentitiesOnly=yes -i ~/.ssh/nbri_deploy -T git@github.com
git remote set-url origin git@github.com:<owner>/<repo>.git
```

When the repository moves to another account, only the remote URL changes; the same
deploy key can be added to the new repository.

## Checks

```bash
systemctl list-timers nbri-rainfall.timer
journalctl -u nbri-rainfall -n 50 --no-pager
git -C /home/ubuntu/nbri-rainfall log --oneline -3
```
