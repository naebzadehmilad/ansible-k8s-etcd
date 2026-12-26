# Ubuntu 24.04 amd64, fresh Kubernetes nodes (not an upgrade)

Keep your inventory. inventory.example contains three masters and no workers.
Use an Ansible controller with ansible-core 2.16+ and working SSH as root.
Review vars/vars.yml first. FRIST_NODENAME matches the actual short hostname.
Confirm the example VIP is unused and VRID unique per L2 domain. The masters
must exchange VRRP protocol 112, and clients must reach VIP port 6449.
The example uses multicast without the original literal AH password. Use a
trusted isolated network. Check that the selected interface carries the VIP.
The default route address is used for the API server on each master.
Review POD_SUBNET (original public 20.8.0.0/16); choose a non-overlapping
private range matching your CNI before initialization. No CNI is installed.
Only run this on a new cluster. The full play targets all k8s hosts and requires
all k8s-master members to belong to k8s. Do not use --limit or --tags to bypass
the checks. Review existing containerd configuration; it is backed up and replaced.
Do not install over conflicting Ubuntu containerd/runc or Docker packages.
A functioning DNS resolver is required. DNS_SERVER is retained for compatibility
and resolv.conf is left alone. Set USE_PROXY, http_proxy and https_proxy in vars/vars.yml. Snap and
containerd use temporary runtime settings for installation and pre-pull. Helm requires snapd when enabled.
The external etcd cluster must already be healthy. Each master needs the files
/etc/etcd/{ca.pem,kubernetes.pem,kubernetes-key.pem} for etcd client TLS.
Do not distribute CA signing keys. No existing Kubernetes PKI is deleted.
Do not use the optional daemon.yml without Docker and your own daemon.j2.

ansible-playbook -i inventory -u root playbook.yml --syntax-check
ansible-playbook -i inventory -u root playbook.yml

Review /opt/master.yml on the first master. Run /opt/run.sh there once.
Keep the printed join tokens and upload-certs key private. Use kubeadm join
for the remaining control planes and workers. Deploy the chosen CNI separately.
tasks/init.yml is only a compatibility entry point to prepare the master files.

Temporary proxy
--------------
USE_PROXY is true by default. Override with -e USE_PROXY=false. False leaves
any pre-existing OS proxy policy alone. No /etc proxy file is created.
Temporary systemd drop-ins under /run are removed in finally on success or
failure, with service restarts before/after. An abrupt SIGKILL can prevent
cleanup until reboot. Only use installation tasks on new machines.
Only pre-pulled images benefit; future CNI/workload pulls need registry access.
VRID 55 is the shared Keepalived virtual router ID, unique per VRRP group on
this L2. It is not a port or VLAN.

Health (read only)
------------------
ansible-playbook -i inventory -u root health-check.yml -e health_stage=setup
ansible-playbook -i inventory -u root health-check.yml
ansible-playbook -i inventory -u root health-check.yml -e health_stage=full

setup runs at the end of playbook.yml before init. Checks installed versions,
CRI, images, services, swap, sysctl, VIP, etcd health and config.
Default init checks the first control-plane registration and every currently
registered master, without requiring the other hosts to have joined yet.
The first master also runs the API checks after /opt/run.sh.
full requires every k8s inventory hostname and master to be registered.
Use the inventory with all masters, not --limit. Node names must match short hostnames.
All modes expect the paths and services from this package. The cluster checks
allow CNI initialization warnings, not missing API components or Unknown state.
This does not test DNS, CNI, failover or workload traffic.
