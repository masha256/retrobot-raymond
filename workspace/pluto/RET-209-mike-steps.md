# RET-209 steps for Mike (T9: provisioning + deploy key)

Snapshot: /home/hermes/pluto-provision-4b7d7fb (git archive of main 4b7d7fb scripts/provision; diff -r clean)
sha256 files/pluto-remote: ce633afb7081d9d5ddb30f4fe3c0b3ecd4dc13ff27320e13a3f23c25dc8d963f

On uranus:
    scp -r /home/hermes/pluto-provision-4b7d7fb <you>@192.168.0.12:/tmp/pluto-provision
On venus:
    cd /tmp/pluto-provision
    sha256sum files/pluto-remote
    echo 'ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAILxn5WyfF4VrhuO41SsNFhmXQGD5+MsqcwrqPicQ/+Hl raymond@uranus pluto-prod' > /tmp/pluto-prod.pub
    ./pluto-host.sh --hostname venus --deploy-key /tmp/pluto-prod.pub --dry-run
    sudo ./pluto-host.sh --hostname venus --deploy-key /tmp/pluto-prod.pub
Paste back the SELF-CHECK line (and any FAIL lines).
