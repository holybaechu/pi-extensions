# Amendment: ab-confirm-sonnet-5-5-code-freehand

2026-12-19 22:09 KST, at the user's request, after 10 of 240 runs had a final outcome. No cost or solve count of this experiment was read before this amendment.

- **Change.** The supervisor was stopped and resumed with `DOCKER_HOST=unix://$XDG_RUNTIME_DIR/docker.sock`, the rootless Docker daemon `mise.toml` now names (b6f825f). Every later run, of every arm, runs its containers there; the runs before used the system daemon.
- **Why.** The system daemon's per-trial bridges reach the host's netlink, and browsers on the machine fail requests with ERR_NETWORK_CHANGED while the bench runs.
- **Effect on the rule.** None planned. The arms' runs interleave, so both daemons serve every arm alike. Rootless networking (slirp4netns or pasta) is slower, which raises agent time and setup time, not tokens or cost. The report lists the switch; the runs from before it stay in.
