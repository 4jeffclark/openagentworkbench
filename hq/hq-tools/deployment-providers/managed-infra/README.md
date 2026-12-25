# managed-infra

Deployment provider for **`operator-tenant`** managed field agents.

- **Owns (MVP):** assume preprovisioned hosts from compute inventory; update inventory **status** / agent-slot occupancy.
- **Does not own (MVP):** creating or retiring LXC/VMs; adding or removing inventory rows (humans do that).
- **Deferred to Release:** Proxmox/hypervisor automation (clone, start, destroy via API).
- **Does not own:** runtime install, persona projection, commission dialogue — those stay on the runtime adapter.

## Commands

```bash
# List inventory
python hq/hq-tools/deployment-providers/managed-infra/bin/inventory-host.py list

# Assume preprovisioned host
python hq/hq-tools/deployment-providers/managed-infra/bin/inventory-host.py assume \
  --inventory hq/ops/compute/compute-inventory.csv --hostname agent-host-01

# Update status (does not add/retire the host)
python hq/hq-tools/deployment-providers/managed-infra/bin/inventory-host.py set-status \
  --hostname agent-host-01 --status IN_USE

# Update agent slot occupancy
python hq/hq-tools/deployment-providers/managed-infra/bin/inventory-host.py set-slot \
  --hostname agent-host-01 --slot 1 --value baseline
```

Status: **mvp5_track_b** (MVP5.6 revised — inventory assume + status).
