# Role: vps.services.urfilter

Deploys and manages [Muse-UR / URFilter](https://github.com/a3974892-cmd/Muse-UR) on Debian/systemd hosts alongside `vps.services.tailscale`.

## Dependencies

- Requires `vps.services.tailscale` to be converged and online on Debian/systemd hosts before enabling `serve`/`funnel`.

## Internal Logic

### Lifecycle & Exposure
- Installs the `urfilter` binary and systemd unit, initializes admin password and `urnetwork` API keys via stdin when unconfigured, and binds local loopback ports with `tailscale serve`/`funnel` exposure.

## Contract

- `urfilter_enabled` controls installation, systemd service, and Tailscale `serve`/`funnel` exposure.
- `urfilter_admin_password` is private Vault input (`no_log: true`) used to initialize the admin password when none is set.
- Listens only on `127.0.0.1:{{ urfilter_port }}` (admin UI via `tailscale serve` on `{{ urfilter_serve_port }}`) and `127.0.0.1:{{ urfilter_agent_port }}` (mobile `/app/`, `/agent/*`, `/s/*` via `tailscale funnel` on `{{ urfilter_funnel_port }}`).
- Rollback stops/disables `urfilter.service`, turns off Tailscale `serve`/`funnel` ports, and preserves `/var/lib/urfilter` state by default.

## 维护与排查
- 查看状态: `systemctl status urfilter` / `urfilter status`
- 查看日志: `journalctl -u urfilter -n 50` 或 `/var/lib/urfilter/urfilter.log`
- 重置手机令牌: `urfilter token`
- 回滚: `make rollback-services.urfilter`
