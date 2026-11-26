#
# Copyright 2018 Red Hat, Inc.
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.
#
"""Defines the abstract generator."""

import copy
import datetime
import json
import re
from collections import defaultdict
from operator import itemgetter
from random import choice
from random import choices
from random import randint
from random import uniform
from string import ascii_lowercase
from uuid import NAMESPACE_DNS
from uuid import uuid4
from uuid import uuid5

from dateutil import parser
from faker import Faker

from nise.generators.generator import AbstractGenerator
from nise.generators.generator import REPORT_TYPE
from nise.generators.ocp.gpu_models import DEFAULT_GPU_MODELS as GPU_MODELS
from nise.generators.ocp.gpu_models import get_fb_total_mib as _get_fb_total_mib
from nise.generators.ocp.gpu_models import supports_profiling as _supports_profiling

FAKER = Faker()

GIGABYTE = 1024 * 1024 * 1024
HOUR = 60 * 60
AWS_RESID_LENGTH = 17

OCP_POD_USAGE = "ocp_pod_usage"
OCP_STORAGE_USAGE = "ocp_storage_usage"
OCP_NODE_LABEL = "ocp_node_label"
OCP_NAMESPACE_LABEL = "ocp_namespace_label"
OCP_VM_USAGE = "ocp_vm_usage"
OCP_ROS_USAGE = "ocp_ros_usage"
OCP_ROS_NAMESPACE_USAGE = "ocp_ros_namespace_usage"
OCP_ROS_CLUSTER_QUOTA = "ocp_ros_cluster_quota"
OCP_ROS_VM_USAGE = "ocp_ros_vm_usage"
OCP_ROS_VM_GPU_DEVICE = "ocp_ros_vm_gpu_device"
OCP_ROS_VM_PVC = "ocp_ros_vm_pvc"
OCP_GPU_USAGE = "ocp_gpu_usage"
OCP_SNAPSHOT_INVENTORY = "ocp_snapshot_inventory"
OCP_HCP_CAPACITY = "ros-openshift-hcp-capacity"
OCP_HCP_NODEPOOL = "ros-openshift-nodepool"
OCP_HCP_SLO = "ros-openshift-slo"
OCP_HCP_APITAX = "ros-openshift-apitax"
OCP_POD_USAGE_COLUMNS = (
    "report_period_start",
    "report_period_end",
    "interval_start",
    "interval_end",
    "pod",
    "namespace",
    "node",
    "resource_id",
    "pod_usage_cpu_core_seconds",
    "pod_request_cpu_core_seconds",
    "pod_limit_cpu_core_seconds",
    "pod_usage_memory_byte_seconds",
    "pod_request_memory_byte_seconds",
    "pod_limit_memory_byte_seconds",
    "node_capacity_cpu_cores",
    "node_capacity_cpu_core_seconds",
    "node_capacity_memory_bytes",
    "node_capacity_memory_byte_seconds",
    "pod_labels",
)
OCP_STORAGE_COLUMNS = (
    "report_period_start",
    "report_period_end",
    "interval_start",
    "interval_end",
    "namespace",
    "pod",
    "vm_name",
    "node",
    "persistentvolumeclaim",
    "persistentvolume",
    "storageclass",
    "csi_driver",
    "csi_volume_handle",
    "persistentvolumeclaim_capacity_bytes",
    "persistentvolumeclaim_capacity_byte_seconds",
    "volume_request_storage_byte_seconds",
    "persistentvolumeclaim_usage_byte_seconds",
    "persistentvolume_labels",
    "persistentvolumeclaim_labels",
)
OCP_NODE_LABEL_COLUMNS = (
    "report_period_start",
    "report_period_end",
    "interval_start",
    "interval_end",
    "node",
    "node_labels",
)
OCP_NAMESPACE_LABEL_COLUMNS = (
    "report_period_start",
    "report_period_end",
    "interval_start",
    "interval_end",
    "namespace",
    "namespace_labels",
)
OCP_VM_COLUMNS = (
    "report_period_start",
    "report_period_end",
    "interval_start",
    "interval_end",
    "node",
    "resource_id",
    "namespace",
    "vm_name",
    "vm_instance_type",
    "vm_os",
    "vm_guest_os_arch",
    "vm_guest_os_name",
    "vm_guest_os_version",
    "vm_uptime_total_seconds",
    "vm_cpu_limit_cores",
    "vm_cpu_limit_core_seconds",
    "vm_cpu_request_cores",
    "vm_cpu_request_core_seconds",
    "vm_cpu_request_sockets",
    "vm_cpu_request_socket_seconds",
    "vm_cpu_request_threads",
    "vm_cpu_request_thread_seconds",
    "vm_cpu_usage_total_seconds",
    "vm_memory_limit_bytes",
    "vm_memory_limit_byte_seconds",
    "vm_memory_request_bytes",
    "vm_memory_request_byte_seconds",
    "vm_memory_usage_byte_seconds",
    "vm_device",
    "vm_volume_mode",
    "vm_persistentvolumeclaim_name",
    "vm_disk_allocated_size_byte_seconds",
    "vm_labels",
)
OCP_ROS_VM_COLUMNS = (
    "interval_start",
    "interval_end",
    "vm_name",
    "namespace",
    "node_name",
    "guest_os",
    "cpu_usage_mc",
    "cpu_request_mc",
    "cpu_limit_mc",
    "memory_usage_kib",
    "memory_request_kib",
    "memory_available_kib",
    "disk_allocated_bytes",
    "filesystem_used_bytes",
    "filesystem_capacity_bytes",
    "disk_read_iops",
    "disk_write_iops",
    "disk_read_bytes_per_sec",
    "disk_write_bytes_per_sec",
    "restart_count",
    "gpu_count",
    "gpu_model",
    "gpu_utilization_avg",
    "gpu_utilization_max",
    "gpu_fb_used_avg_mib",
    "gpu_fb_used_max_mib",
    "gpu_sm_active_avg",
    "gpu_tensor_active_avg",
    "gpu_dram_active_avg",
    "gpu_mig_profile",
    "gpu_max_slices",
    "net_rx_bytes_per_sec",
    "net_tx_bytes_per_sec",
    "net_rx_packets_per_sec",
    "net_tx_packets_per_sec",
    "net_rx_drops_per_sec",
    "net_tx_drops_per_sec",
)
OCP_ROS_VM_GPU_DEVICE_COLUMNS = (
    "interval_start",
    "namespace",
    "vm_name",
    "gpu_uuid",
    "gpu_model",
    "utilization_avg",
    "utilization_max",
    "fb_used_avg_mib",
    "fb_used_max_mib",
    "sm_active_avg",
    "tensor_active_avg",
    "dram_active_avg",
    "mig_profile",
    "max_slices",
)
OCP_ROS_VM_PVC_COLUMNS = (
    "interval_start",
    "interval_end",
    "vm_name",
    "namespace",
    "node_name",
    "pvc_name",
    "disk_capacity_bytes",
    "volume_mode",
)
OCP_ROS_USAGE_COLUMN = (
    "interval_start",
    "interval_end",
    "report_period_start",
    "report_period_end",
    "namespace",
    "node",
    "resource_id",
    "node_capacity_cpu_cores",
    "node_capacity_memory_bytes",
    "node_capacity_pods",
    "machineset_name",
    "node_allocatable_cpu_cores",
    "node_allocatable_memory_bytes",
    "node_allocatable_gpu_count",
    "instance_type",
    "pod",
    "container_name",
    "owner_name",
    "owner_kind",
    "workload",
    "workload_type",
    "image_name",
    "cpu_request_container_avg",
    "cpu_request_container_sum",
    "cpu_limit_container_avg",
    "cpu_limit_container_sum",
    "cpu_usage_container_avg",
    "cpu_usage_container_min",
    "cpu_usage_container_max",
    "cpu_usage_container_sum",
    "cpu_throttle_container_avg",
    "cpu_throttle_container_max",
    "cpu_throttle_container_min",
    "cpu_throttle_container_sum",
    "memory_request_container_avg",
    "memory_request_container_sum",
    "memory_limit_container_avg",
    "memory_limit_container_sum",
    "memory_usage_container_avg",
    "memory_usage_container_min",
    "memory_usage_container_max",
    "memory_usage_container_sum",
    "memory_rss_usage_container_avg",
    "memory_rss_usage_container_min",
    "memory_rss_usage_container_max",
    "memory_rss_usage_container_sum",
    "oom_count",
    "workload_pod_count",
    "desired_replicas",
    "available_replicas",
    "accelerator_model_name",
    "accelerator_profile_name",
    "gpu_uuid",
    "accelerator_frame_buffer_usage_min",
    "accelerator_frame_buffer_usage_max",
    "accelerator_frame_buffer_usage_avg",
    "tensor_pipe_active_min",
    "tensor_pipe_active_max",
    "tensor_pipe_active_avg",
    "dram_active_min",
    "dram_active_max",
    "dram_active_avg",
    "sm_active_min",
    "sm_active_max",
    "sm_active_avg",
    # Reliability signals for ROS codes 86/87 (#683), appended at the end
    # so existing header adjacency stays untouched.
    "restart_count",
    "node_pressure_memory",
    "node_pressure_disk",
    "node_pressure_pid",
)
OCP_ROS_NAMESPACE_USAGE_COLUMN = (
    "report_period_start",
    "report_period_end",
    "interval_start",
    "interval_end",
    "namespace",
    "quota_name",
    "cpu_request_namespace_sum",
    "cpu_request_namespace_used",
    "cpu_limit_namespace_sum",
    "cpu_limit_namespace_used",
    "cpu_usage_namespace_avg",
    "cpu_usage_namespace_max",
    "cpu_usage_namespace_min",
    "cpu_throttle_namespace_avg",
    "cpu_throttle_namespace_max",
    "cpu_throttle_namespace_min",
    "memory_request_namespace_sum",
    "memory_request_namespace_used",
    "memory_limit_namespace_sum",
    "memory_limit_namespace_used",
    "storage_request_namespace_hard",
    "storage_request_namespace_used",
    "pods_namespace_hard",
    "pods_namespace_used",
    "object_count_namespace_hard",
    "object_count_namespace_used",
    "memory_usage_namespace_avg",
    "memory_usage_namespace_max",
    "memory_usage_namespace_min",
    "memory_rss_usage_namespace_avg",
    "memory_rss_usage_namespace_max",
    "memory_rss_usage_namespace_min",
    "namespace_running_pods_max",
    "namespace_running_pods_avg",
    "namespace_total_pods_max",
    "namespace_total_pods_avg",
)
OCP_ROS_CLUSTER_QUOTA_COLUMN = (
    "report_period_start",
    "report_period_end",
    "interval_start",
    "interval_end",
    "cluster_quota_name",
    "cpu_request_hard",
    "cpu_request_used",
    "cpu_limit_hard",
    "cpu_limit_used",
    "memory_request_hard",
    "memory_request_used",
    "memory_limit_hard",
    "memory_limit_used",
    "storage_request_hard",
    "storage_request_used",
    "pods_hard",
    "pods_used",
    "object_count_hard",
    "object_count_used",
    "namespaces",
)
# Operator-aligned defaults when YAML does not override CRQ storage/pods/object_count.
_DEFAULT_CRQ_STORAGE_HARD_BYTES = 100 * GIGABYTE
_DEFAULT_CRQ_STORAGE_USED_BYTES = 40 * GIGABYTE
_DEFAULT_CRQ_PODS_HARD = 50
_DEFAULT_CRQ_PODS_USED = 20
_DEFAULT_CRQ_OBJECT_COUNT_HARD = 100
_DEFAULT_CRQ_OBJECT_COUNT_USED = 45
_DEFAULT_CRQ_NAMESPACES = "namespace-1,namespace-2"
OCP_GPU_USAGE_COLUMNS = (
    "report_period_start",
    "report_period_end",
    "interval_start",
    "interval_end",
    "node",
    "namespace",
    "pod",
    "gpu_uuid",
    "gpu_model_name",
    "gpu_vendor_name",
    "gpu_memory_capacity_mib",
    "gpu_pod_uptime",
    "mig_instance_id",
    "mig_profile",
    "mig_strategy",
)
OCP_SNAPSHOT_INVENTORY_COLUMNS = (
    "interval_start",
    "interval_end",
    "namespace",
    "snapshot_name",
    "source_pvc_name",
    "volume_snapshot_class",
    "storageclass",
    "creation_timestamp",
    "restore_size_bytes",
    "ready_to_use",
    "source_pvc_exists",
    "restored_pvc_count",
    "labels",
)

# HCP fleet-capacity snapshot: the 25-column KMO/operator contract, in
# order. This must byte-match librobne/csv HCPCapacityHeader in
# ros-ocp-backend (single consumer of the file); column drift is a
# contract break, not a nise-internal change.
OCP_HCP_CAPACITY_COLUMNS = (
    "observed_at",
    "mce_sampled_at",
    "operator_version",
    "ocp_version",
    "mce_version",
    "native_model_version",
    "collection_interval_minutes",
    "upload_cycle_minutes",
    "inventory_complete",
    "current_hc_count",
    "ready_hcp_count",
    "average_ready_hcp_qps",
    "ready_hcp_qps_known",
    "hosted_availability_basis",
    "eligible_worker_cpu_allocatable_millicores",
    "eligible_worker_memory_allocatable_bytes",
    "eligible_worker_max_pods",
    "worker_placement_known",
    "pressure_state",
    "mce_request_max_hcs",
    "mce_low_qps_max_hcs",
    "mce_average_qps_max_hcs",
    "mce_medium_qps_max_hcs",
    "mce_high_qps_max_hcs",
    "shared_infrastructure",
)

# NodePool rollup columns (#727): the operator's hosted NodePool
# emission, consumed by robne (librobne/csv/parse_nodepool.go) for the
# W8 sleep advisory's worker-node facts and the zombie short lane's
# parked-pool readings (#674).
OCP_HCP_NODEPOOL_COLUMNS = (
    "hc_cluster_id",
    "pool_name",
    "window_start",
    "window_end",
    "spec_replicas",
    "status_replicas",
    "autoscaling",
    "collected_at",
    "source",
)

# SLO bucket rollup columns (#728): the operator's hosted API latency
# histogram emission, consumed by robne (librobne/csv/parse_slo.go) for
# the headroom H leg (#723) and the zombie API context.
OCP_HCP_SLO_COLUMNS = (
    "hc_cluster_id",
    "window_start",
    "window_end",
    "verb_group",
    "le",
    "bucket_count",
    "collected_at",
    "source",
)

# API-tax rollup columns (#728): the operator's webhook latency/rejection
# emission, consumed by robne (librobne/csv/parse_apitax.go) for the W5
# advisory (#724). total/rejected are denormalized onto the +Inf row only
# (empty strings elsewhere — never zero-filled).
OCP_HCP_APITAX_COLUMNS = (
    "webhook_name",
    "window_start",
    "window_end",
    "le",
    "bucket_count",
    "total_count",
    "rejected_count",
    "collected_at",
    "source",
)

# Default knobs reproduce the hand-verified healthy-fleet fixture from
# ros-ocp-backend (librobne/hcp capacity_test.go): 64 vCPU / 128 GiB /
# 1500 maxPods of eligible workers, 4 hosted clusters, 2 ready, base QPS
# 300, highly available, complete inventory, known placement, unknown
# pressure (v1 never claims clear), MCE refs request/average=8, low
# absent, medium=4, high=2 -> capacity scenarios 7/7/7/5/3 with headroom
# +3/+3/+3/+1/-1. mce refs stay frozen across the series (the real
# hcp-mgmt may-be-stale shape) while QPS moves hourly.
HCP_CAPACITY_DEFAULTS = {
    "operator_version": "deadbeef",
    "ocp_version": "4.22.17",
    "mce_version": "",
    "collection_interval_minutes": 60,
    "upload_cycle_minutes": 360,
    "inventory_complete": True,
    "current_hc_count": 4,
    "ready_hcp_count": 2,
    "base_ready_hcp_qps": 300.0,
    "ready_hcp_qps_known": True,
    "hosted_availability_basis": "highly_available",
    "eligible_worker_cpu_allocatable_millicores": 64000,
    "eligible_worker_memory_allocatable_bytes": 137438953472,
    "eligible_worker_max_pods": 1500,
    "worker_placement_known": True,
    "pressure_state": "unknown",
    "mce_request_max_hcs": 8,
    "mce_low_qps_max_hcs": None,
    "mce_average_qps_max_hcs": 8,
    "mce_medium_qps_max_hcs": 4,
    "mce_high_qps_max_hcs": 2,
    "shared_infrastructure": False,
}

COST_OCP_REPORT_TYPE_TO_COLS = {
    OCP_POD_USAGE: OCP_POD_USAGE_COLUMNS,
    OCP_STORAGE_USAGE: OCP_STORAGE_COLUMNS,
    OCP_NODE_LABEL: OCP_NODE_LABEL_COLUMNS,
    OCP_NAMESPACE_LABEL: OCP_NAMESPACE_LABEL_COLUMNS,
    OCP_VM_USAGE: OCP_VM_COLUMNS,
    OCP_GPU_USAGE: OCP_GPU_USAGE_COLUMNS,
}

ROS_OCP_REPORT_TYPE_TO_COLS = {
    OCP_ROS_USAGE: OCP_ROS_USAGE_COLUMN,
    OCP_ROS_NAMESPACE_USAGE: OCP_ROS_NAMESPACE_USAGE_COLUMN,
    OCP_ROS_CLUSTER_QUOTA: OCP_ROS_CLUSTER_QUOTA_COLUMN,
    OCP_ROS_VM_USAGE: OCP_ROS_VM_COLUMNS,
    OCP_ROS_VM_GPU_DEVICE: OCP_ROS_VM_GPU_DEVICE_COLUMNS,
    OCP_ROS_VM_PVC: OCP_ROS_VM_PVC_COLUMNS,
    OCP_SNAPSHOT_INVENTORY: OCP_SNAPSHOT_INVENTORY_COLUMNS,
    OCP_STORAGE_USAGE: OCP_STORAGE_COLUMNS,
    OCP_HCP_CAPACITY: OCP_HCP_CAPACITY_COLUMNS,
    OCP_HCP_NODEPOOL: OCP_HCP_NODEPOOL_COLUMNS,
    OCP_HCP_SLO: OCP_HCP_SLO_COLUMNS,
    OCP_HCP_APITAX: OCP_HCP_APITAX_COLUMNS,
}

DEFAULT_CLUSTER_RESOURCE_QUOTA_NAMES = ("team-frontend", "team-backend", "team-platform")

OCP_REPORT_TYPE_TO_COLS = COST_OCP_REPORT_TYPE_TO_COLS | ROS_OCP_REPORT_TYPE_TO_COLS

# No recommendations are generated for job and manual_pod workloads! Keep these two options as the last two items
# in the dict to guarantee they are not randomly picked in get_owner_workload function.
OCP_OWNER_WORKLOAD_CHOICES = {
    "deployment": (None, "ReplicaSet", None, "deployment"),
    "replicaset": (None, "ReplicaSet", "<none>", "deployment"),  # manually created ReplicaSet
    "replicationcontroller": (
        None,
        "ReplicationController",
        "<none>",
        "deploymentconfig",
    ),  # manually created ReplicationController
    "deploymentconfig": (None, "ReplicationController", None, "deploymentconfig"),
    "statefulset": (None, "StatefulSet", None, "statefulset"),
    "daemonset": (None, "DaemonSet", None, "daemonset"),
    "domain": (None, "Domain", None, "domain"),  # WebLogic Domain CRD
    "job": (None, "Job", None, "job"),  # not supported by Kruize - recommendation won't be generated!
    "manual_pod": ("<none>", "<none>", None, None),  # manually created Pod - recommendation won't be generated!
}
VM_OS_TYPES = (
    "alpine",
    "centos.stream10",
    "centos.stream10.desktop",
    "centos.stream9",
    "centos.stream9.desktop",
    "centos.stream9.dpdk",
    "cirros",
    "debian",
    "fedora",
    "fedora.arm64",
    "fedora.s390x",
    "legacy",
    "linux",
    "linux.efi",
    "opensuse.leap",
    "opensuse.tumbleweed",
    "oraclelinux",
    "rhel.10",
    "rhel.10.arm64",
    "rhel.7",
    "rhel.7.desktop",
    "rhel.8",
    "rhel.8.desktop",
    "rhel.8.dpdk",
    "rhel.9",
    "rhel.9.arm64",
    "rhel.9.desktop",
    "rhel.9.dpdk",
    "rhel.9.realtime",
    "rhel.9.s390x",
    "sles",
    "ubuntu",
    "windows.10",
    "windows.10.virtio",
    "windows.11",
    "windows.11.virtio",
    "windows.2k16",
    "windows.2k16.virtio",
    "windows.2k19",
    "windows.2k19.virtio",
    "windows.2k22",
    "windows.2k22.virtio",
    "windows.2k25",
    "windows.2k25.virtio",
)

VM_INSTANCE_TYPES = (
    "cx1.2xlarge",
    "cx1.4xlarge",
    "cx1.8xlarge",
    "cx1.large",
    "cx1.medium",
    "cx1.xlarge",
    "m1.2xlarge",
    "m1.4xlarge",
    "m1.8xlarge",
    "m1.large",
    "m1.xlarge",
    "n1.2xlarge",
    "n1.4xlarge",
    "n1.8xlarge",
    "n1.large",
    "n1.medium",
    "n1.xlarge",
    "o1.2xlarge",
    "o1.4xlarge",
    "o1.8xlarge",
    "o1.large",
    "o1.medium",
    "o1.micro",
    "o1.nano",
    "o1.small",
    "o1.xlarge",
    "rt1.2xlarge",
    "rt1.4xlarge",
    "rt1.8xlarge",
    "rt1.large",
    "rt1.medium",
    "rt1.micro",
    "rt1.small",
    "rt1.xlarge",
    "u1.2xlarge",
    "u1.2xmedium",
    "u1.4xlarge",
    "u1.8xlarge",
    "u1.large",
    "u1.medium",
    "u1.micro",
    "u1.nano",
    "u1.small",
    "u1.xlarge",
)

VM_GUEST_ARCH = (
    "x86_64",
    "s390x",
    "aarch64",
    "ppc64le",
)

VM_GUEST_OS = (
    "Windows",
    "Red Hat Linux Enterprise",
    "CentOS",
    "Fedora",
    "Ubuntu",
)

VM_GUEST_VERSION = ("10.0", "7.5", "8.1", "9.5")

GPU_VENDOR = "nvidia_com_gpu"


def _gen_ros_gpu_metrics(gpu_model, gpu_memory_mib, mig_profile=None, overrides=None):
    """Generate realistic GPU profiling metrics for a ROS CSV row.

    Returns a dict with the 14 GPU columns. For Tier 1 GPUs, generates
    all profiling metrics. For Tier 2, only frame buffer usage.

    ``overrides`` is an optional dict from the YAML gpu spec that can pin
    specific metric values instead of using random generation.  Supported
    keys: ``sm_active_avg``, ``tensor_pipe_active_avg``,
    ``dram_active_avg``, ``fb_usage_avg`` (MiB).
    """
    overrides = overrides or {}

    fb_capacity = gpu_memory_mib
    if mig_profile:
        fb_capacity = min(fb_capacity, gpu_memory_mib // 2)

    fb_usage_avg = overrides.get("fb_usage_avg", round(uniform(0.1, 0.9) * fb_capacity, 1))
    fb_usage_min = round(max(0, fb_usage_avg * uniform(0.5, 0.95)), 1)
    fb_usage_max = round(min(fb_capacity, fb_usage_avg * uniform(1.05, 1.5)), 1)

    metrics = {
        "accelerator_model_name": gpu_model,
        "accelerator_profile_name": mig_profile or "",
        "accelerator_frame_buffer_usage_min": fb_usage_min,
        "accelerator_frame_buffer_usage_max": fb_usage_max,
        "accelerator_frame_buffer_usage_avg": fb_usage_avg,
    }

    has_profiling_overrides = any(
        overrides.get(k) not in (None, "") for k in ("sm_active_avg", "tensor_pipe_active_avg", "dram_active_avg")
    )
    if _supports_profiling(gpu_model) or has_profiling_overrides:
        tensor = overrides.get("tensor_pipe_active_avg", round(uniform(0.0, 0.85), 4))
        dram = overrides.get("dram_active_avg", round(uniform(0.05, 0.95), 4))
        sm = overrides.get("sm_active_avg", round(uniform(0.05, 0.90), 4))
        metrics.update(
            {
                "tensor_pipe_active_min": round(max(0, tensor * uniform(0.3, 0.9)), 4),
                "tensor_pipe_active_max": round(min(1.0, tensor * uniform(1.1, 1.8)), 4),
                "tensor_pipe_active_avg": tensor,
                "dram_active_min": round(max(0, dram * uniform(0.4, 0.9)), 4),
                "dram_active_max": round(min(1.0, dram * uniform(1.1, 1.6)), 4),
                "dram_active_avg": dram,
                "sm_active_min": round(max(0, sm * uniform(0.3, 0.9)), 4),
                "sm_active_max": round(min(1.0, sm * uniform(1.1, 1.7)), 4),
                "sm_active_avg": sm,
            }
        )
    else:
        for key in (
            "tensor_pipe_active_min",
            "tensor_pipe_active_max",
            "tensor_pipe_active_avg",
            "dram_active_min",
            "dram_active_max",
            "dram_active_avg",
            "sm_active_min",
            "sm_active_max",
            "sm_active_avg",
        ):
            metrics[key] = ""

    return metrics


_EMPTY_GPU_METRICS = {
    "accelerator_model_name": "",
    "accelerator_profile_name": "",
    "gpu_uuid": "",
    "accelerator_frame_buffer_usage_min": "",
    "accelerator_frame_buffer_usage_max": "",
    "accelerator_frame_buffer_usage_avg": "",
    "tensor_pipe_active_min": "",
    "tensor_pipe_active_max": "",
    "tensor_pipe_active_avg": "",
    "dram_active_min": "",
    "dram_active_max": "",
    "dram_active_avg": "",
    "sm_active_min": "",
    "sm_active_max": "",
    "sm_active_avg": "",
}


def get_storage_class_and_driver():
    return choice(
        (
            ("gp3-csi", "ebs.csi.aws.com"),
            ("fast", "disk.csi.azure.com"),
            ("slow", "disk.csi.azure.com"),
            ("gold", "pd.csi.storage.gke.io"),
        )
    )


def get_owner_workload(pod, workload=None):
    if not workload:
        workload = choice(list(OCP_OWNER_WORKLOAD_CHOICES.keys())[:-2])  # omit job and manual_pod from random choices
    lookup = OCP_OWNER_WORKLOAD_CHOICES.get(workload.lower())
    if lookup is None:
        # Arbitrary CRD workload type from static YAML (e.g., "domain" → owner_kind "Domain")
        return pod, workload.capitalize(), pod, workload.lower()
    on, ok, wl, wt = lookup
    if on == "<none>" and wl == "<none>":  # manually created Pod
        return on, ok, wl, wt
    elif wl == "<none>":  # manually created ReplicaSet or ReplicationController
        return pod, ok, wl, wt
    return pod, ok, pod, wt


def _quota_bytes(quota_config, gig_key, byte_key, default):
    """Return a byte value; the `_gig` spelling wins when both keys are present.

    This is the single place the byte/GiB precedence lives for quota values:
    `_gig` is GiB (multiplied by 1024^3) and beats the byte-named key, matching
    the convention `memory_request_hard_gig` has always had.
    """
    gig_value = quota_config.get(gig_key)
    if gig_value is not None:
        return float(gig_value) * GIGABYTE
    return float(quota_config.get(byte_key, default))


def _quota_cpu_used_value(quota_config, config_key, pod_sum, standalone_range, constant_values):
    if config_key in quota_config:
        return round(float(quota_config[config_key]), 5)
    if pod_sum > 0:
        ratio = 0.5 if constant_values else uniform(0.4, 0.95)
        return round(ratio * pod_sum, 5)
    low, high = standalone_range
    return round(uniform(low, high), 5)


def _quota_memory_used_value(quota_config, config_key, pod_sum, standalone_gig_range, constant_values):
    """Return a used memory value from YAML, else derived from pod usage.

    `config_key` is the `_gig` spelling; its byte-named counterpart is accepted
    too and `_quota_bytes` settles which one wins when both are present.
    """
    byte_key = config_key.removesuffix("_gig")
    if config_key in quota_config or byte_key in quota_config:
        return round(_quota_bytes(quota_config, config_key, byte_key, 0), 5)
    if pod_sum > 0:
        ratio = 0.5 if constant_values else uniform(0.4, 0.95)
        return round(ratio * pod_sum, 5)
    low_gig, high_gig = standalone_gig_range
    return round(uniform(low_gig, high_gig) * GIGABYTE, 5)


def namespace_quota_used_values(
    quota_config,
    cpu_request_sum,
    cpu_limit_sum,
    memory_request_sum,
    memory_limit_sum,
    constant_values_ros_ocp=False,
):
    """Return kube_resourcequota type=used values for a namespace (cores and bytes)."""
    cpu_request_used = _quota_cpu_used_value(
        quota_config, "cpu_request_used", cpu_request_sum, (0.5, 8.0), constant_values_ros_ocp
    )
    cpu_limit_used = _quota_cpu_used_value(
        quota_config, "cpu_limit_used", cpu_limit_sum, (0.5, 8.0), constant_values_ros_ocp
    )
    memory_request_used = _quota_memory_used_value(
        quota_config, "memory_request_used_gig", memory_request_sum, (0.5, 16.0), constant_values_ros_ocp
    )
    memory_limit_used = _quota_memory_used_value(
        quota_config, "memory_limit_used_gig", memory_limit_sum, (0.5, 16.0), constant_values_ros_ocp
    )

    if "cpu_request_used" not in quota_config and cpu_request_sum > 0:
        cpu_request_used = min(cpu_request_used, cpu_request_sum)
    if "cpu_limit_used" not in quota_config and cpu_limit_sum > 0:
        cpu_limit_used = min(cpu_limit_used, cpu_limit_sum)
    if (
        "memory_request_used" not in quota_config
        and "memory_request_used_gig" not in quota_config
        and memory_request_sum > 0
    ):
        memory_request_used = min(memory_request_used, memory_request_sum)
    if "memory_limit_used" not in quota_config and "memory_limit_used_gig" not in quota_config and memory_limit_sum > 0:
        memory_limit_used = min(memory_limit_used, memory_limit_sum)

    return {
        "cpu_request_namespace_used": cpu_request_used,
        "cpu_limit_namespace_used": cpu_limit_used,
        "memory_request_namespace_used": memory_request_used,
        "memory_limit_namespace_used": memory_limit_used,
    }


def namespace_quota_extended_values(quota_config, constant_values_ros_ocp=False):
    """Optional per-ResourceQuota storage/pods/object-count for ROS namespace CSV.

    Storage accepts both spellings and `_quota_bytes` settles the precedence,
    exactly as the cluster-quota path does (#824). The default stays this
    function's own 50 GiB — deliberately different from the CRQ default, so
    the two must not share a constant.
    """
    storage_hard = _quota_bytes(
        quota_config,
        "storage_request_hard_gig",
        "storage_request_hard",
        50 * 1024**3,
    )
    storage_used = _quota_bytes(
        quota_config,
        "storage_request_used_gig",
        "storage_request_used",
        storage_hard * (0.65 if constant_values_ros_ocp else uniform(0.3, 0.85)),
    )
    pods_hard = int(quota_config.get("pods_hard", 50))
    pods_used = int(quota_config.get("pods_used", max(1, int(pods_hard * 0.6))))
    object_hard = int(quota_config.get("object_count_hard", 100))
    object_used = int(quota_config.get("object_count_used", max(1, int(object_hard * 0.5))))
    storage_used = min(storage_used, storage_hard)
    pods_used = min(pods_used, pods_hard)
    object_used = min(object_used, object_hard)
    return {
        "quota_name": quota_config.get("name") or quota_config.get("quota_name") or "compute-quota",
        "storage_request_namespace_hard": round(storage_hard, 5),
        "storage_request_namespace_used": round(storage_used, 5),
        "pods_namespace_hard": pods_hard,
        "pods_namespace_used": pods_used,
        "object_count_namespace_hard": object_hard,
        "object_count_namespace_used": object_used,
    }


def cluster_quota_used_ratio(quota_config, hard_key, used_key, constant_values_ros_ocp=False):
    """Return a used/hard ratio for cluster quota (default 30–85% of hard)."""
    if used_key in quota_config:
        hard = float(quota_config.get(hard_key, 0) or 0)
        used = float(quota_config[used_key])
        if hard > 0:
            return min(used / hard, 1.0)
        return 0.65
    if constant_values_ros_ocp:
        return 0.65
    return uniform(0.3, 0.85)


def cluster_quota_hard_and_used_values(quota_config, constant_values_ros_ocp=False):
    """Return ClusterResourceQuota hard and used values (CPU cores, memory bytes)."""
    cpu_request_hard = float(quota_config.get("cpu_request_hard", randint(10, 50)))
    cpu_limit_hard = float(quota_config.get("cpu_limit_hard", cpu_request_hard * 2))

    memory_request_hard = _quota_bytes(
        quota_config, "memory_request_hard_gig", "memory_request_hard", randint(20, 100) * GIGABYTE
    )
    memory_limit_hard = _quota_bytes(
        quota_config, "memory_limit_hard_gig", "memory_limit_hard", memory_request_hard * 2
    )

    cpu_request_ratio = cluster_quota_used_ratio(
        quota_config, "cpu_request_hard", "cpu_request_used", constant_values_ros_ocp
    )
    cpu_limit_ratio = cluster_quota_used_ratio(
        quota_config, "cpu_limit_hard", "cpu_limit_used", constant_values_ros_ocp
    )
    memory_request_ratio = cluster_quota_used_ratio(
        quota_config, "memory_request_hard", "memory_request_used", constant_values_ros_ocp
    )
    memory_limit_ratio = cluster_quota_used_ratio(
        quota_config, "memory_limit_hard", "memory_limit_used", constant_values_ros_ocp
    )

    if "cpu_request_used" in quota_config:
        cpu_request_used = float(quota_config["cpu_request_used"])
    else:
        cpu_request_used = round(cpu_request_hard * cpu_request_ratio, 5)

    if "cpu_limit_used" in quota_config:
        cpu_limit_used = float(quota_config["cpu_limit_used"])
    else:
        cpu_limit_used = round(cpu_limit_hard * cpu_limit_ratio, 5)

    memory_request_used = round(
        _quota_bytes(
            quota_config,
            "memory_request_used_gig",
            "memory_request_used",
            memory_request_hard * memory_request_ratio,
        ),
        5,
    )
    memory_limit_used = round(
        _quota_bytes(
            quota_config,
            "memory_limit_used_gig",
            "memory_limit_used",
            memory_limit_hard * memory_limit_ratio,
        ),
        5,
    )

    cpu_request_used = min(cpu_request_used, cpu_request_hard)
    cpu_limit_used = min(cpu_limit_used, cpu_limit_hard)
    memory_request_used = min(memory_request_used, memory_request_hard)
    memory_limit_used = min(memory_limit_used, memory_limit_hard)

    # Storage obeys the same `_quota_bytes` rule as memory: a `_gig` spelling
    # wins over the byte-named key, so a hand-authored fixture can stay in GiB
    # while computed values keep their exact byte form.
    storage_request_hard = _quota_bytes(
        quota_config, "storage_request_hard_gig", "storage_request_hard", _DEFAULT_CRQ_STORAGE_HARD_BYTES
    )
    storage_request_used = _quota_bytes(
        quota_config, "storage_request_used_gig", "storage_request_used", _DEFAULT_CRQ_STORAGE_USED_BYTES
    )
    pods_hard = int(quota_config.get("pods_hard", _DEFAULT_CRQ_PODS_HARD))
    pods_used = int(quota_config.get("pods_used", _DEFAULT_CRQ_PODS_USED))
    object_count_hard = int(quota_config.get("object_count_hard", _DEFAULT_CRQ_OBJECT_COUNT_HARD))
    object_count_used = int(quota_config.get("object_count_used", _DEFAULT_CRQ_OBJECT_COUNT_USED))
    namespaces = quota_config.get("namespaces", _DEFAULT_CRQ_NAMESPACES)
    if isinstance(namespaces, list):
        namespaces = ",".join(str(n).strip() for n in namespaces if str(n).strip())

    storage_request_used = min(storage_request_used, storage_request_hard)
    pods_used = min(pods_used, pods_hard)
    object_count_used = min(object_count_used, object_count_hard)

    return {
        "cluster_quota_name": quota_config["name"],
        "cpu_request_hard": round(cpu_request_hard, 5),
        "cpu_request_used": cpu_request_used,
        "cpu_limit_hard": round(cpu_limit_hard, 5),
        "cpu_limit_used": cpu_limit_used,
        "memory_request_hard": round(memory_request_hard, 5),
        "memory_request_used": memory_request_used,
        "memory_limit_hard": round(memory_limit_hard, 5),
        "memory_limit_used": memory_limit_used,
        "storage_request_hard": round(storage_request_hard, 5),
        "storage_request_used": round(storage_request_used, 5),
        "pods_hard": pods_hard,
        "pods_used": pods_used,
        "object_count_hard": object_count_hard,
        "object_count_used": object_count_used,
        "namespaces": namespaces,
    }


def generate_randomized_ros_usage(usage_dict, limit_value, generate_constant_value=False):
    if generate_constant_value:
        # will generate constant values
        if usage_value := usage_dict.get("full_period"):
            avg_value = min(round(usage_value, 5), limit_value)
        else:
            avg_value = round(uniform(limit_value * 0.1, limit_value), 5)

        min_value = avg_value
        max_value = avg_value
    else:
        # This will generate randomised values
        # if usage value is provided in yaml -> avg_value = +- 5% of that specified usage value
        if usage_value := usage_dict.get("full_period"):
            avg_value = min(round(uniform(usage_value * 0.95, usage_value * 1.05), 5), limit_value)
        # if usage value is not specified in yaml -> random avg_usage from 10% to 100% of the limit
        else:
            avg_value = round(uniform(limit_value * 0.1, limit_value), 5)

        # min value - random float derived from avg_value,
        min_value = round(uniform(avg_value * 0.8, avg_value), 5)
        # max_value - random float derived from avg_value, but max of limit_value
        max_value = min(round(uniform(avg_value, avg_value * 1.2), 5), limit_value)
    return avg_value, min_value, max_value


def get_vm_instance(vm=None):
    vm = vm or {}
    return {
        "vm_instance_type": vm.get("instance_type") or choice(VM_INSTANCE_TYPES),
        "vm_os": vm.get("os") or choice(VM_OS_TYPES),
        "vm_guest_os_arch": vm.get("guest_os_arch") or choice(VM_GUEST_ARCH),
        "vm_guest_os_name": vm.get("guest_os_name") or choice(VM_GUEST_OS),
        "vm_guest_os_version": vm.get("guest_os_version") or choice(VM_GUEST_VERSION),
    }


def get_vm_from_label(labels):
    if not labels:
        return ""
    for label in labels.split("|"):
        key, value = label.split(":")
        if key == "label_vm_kubevirt_io_name":
            return value


def vm_name_from_virt_launcher_pod(pod):
    """Extract KubeVirt VM name from virt-launcher-<vmi>-<hash> pod names (operator fallback)."""
    if not pod or not pod.startswith("virt-launcher-"):
        return ""
    stripped = pod[len("virt-launcher-") :]
    match = re.search(r"-[a-z0-9]{5}$", stripped)
    if match and match.start() > 0:
        return stripped[: match.start()]
    return stripped


def pod_key(namespace, pod_name):
    """Namespace-qualified identity for pods, VMs, and every map keyed by either.

    Workload names are unique only within a namespace, so two namespaces may
    each run a pod or a VM called "web". Maps keyed by the bare name (pods,
    ros_data, gpus, pod_pvc_map, vm_pod_map values, vms, vm_to_node,
    _filesystem_used_bytes) silently overwrite or share state between them;
    the namespace-qualified key keeps both apart. Kubernetes DNS labels cannot
    contain "/", so the separator is unambiguous. CSV-facing ``pod`` and
    ``vm_name`` columns keep the raw name.

    See https://github.com/pgarciaq/ros-ocp-backend/issues/775 and
    https://github.com/pgarciaq/ros-ocp-backend/issues/821
    """
    return f"{namespace}/{pod_name}"


def unique_identity(namespace, name, used, limit=1000):
    """Return a namespace-scoped name that is not already in ``used`` (#860).

    Random-mode pod and VM names come from ``fake.word()`` plus a three-way
    type draw, so two draws can land on the same ``(namespace, name)`` pair.
    The later write then replaces the earlier identity in the map while the
    namespace list keeps both entries: one workload's usage disappears and the
    list disagrees with the map.

    ``used`` is any container keyed by ``pod_key(namespace, name)`` — the
    ``pods``/``vms`` maps, or a set of identities. Suffixes start at ``-2`` and
    the search stops at ``limit`` candidates so a saturated namespace fails
    loudly instead of looping.

    Suffixing rather than redrawing keeps the random stream intact: a retry
    would consume an extra ``fake.word()`` and shift every later value for a
    fixed seed, changing unrelated CSV output.
    """
    if pod_key(namespace, name) not in used:
        return name
    for suffix in range(2, limit + 2):
        candidate = f"{name}-{suffix}"
        if pod_key(namespace, candidate) not in used:
            return candidate
    raise ValueError(
        f"could not build a unique identity for {name!r} in namespace {namespace!r} after {limit} suffixed candidates"
    )


def machineset_name_from_node(node_name):
    """Derive MachineSet name from node hostname (e.g. worker-0 -> worker, infra-1 -> infra)."""
    if not node_name:
        return ""
    host = node_name.split(".", 1)[0]
    prefix, sep, suffix = host.rpartition("-")
    if sep and suffix.isdigit():
        return prefix
    if "-" in host:
        return host.split("-", 1)[0]
    return host


def node_capacity_pods_for_node(cpu_cores, memory_bytes):
    """kube_node_status_capacity pods: 110 on standard nodes, 250 on large nodes."""
    cores = cpu_cores or 0
    mem = memory_bytes or 0
    if mem >= 128 * GIGABYTE or cores >= 32:
        return 250
    return 110


def ros_node_metadata(node):
    """MachineSet, allocatable, and pod capacity fields for ROS container CSV rows.

    Allocatable CPU/memory default to capacity when YAML omits them. That skips
    the ROS digest fallback (missing/0 allocatable → capacity * 0.93).
    instance_type is optional node YAML; it is not the VM instance_type.
    node_allocatable_gpu_count is set later in _enrich_ros_data_with_gpus.
    """
    name = node.get("name") or ""
    cpu_cores = node.get("cpu_cores")
    memory_bytes = node.get("memory_bytes")
    allocatable_cpu = node.get("node_allocatable_cpu_cores")
    if allocatable_cpu is None:
        allocatable_cpu = node.get("cpu_allocatable")
    if allocatable_cpu is None:
        allocatable_cpu = cpu_cores
    allocatable_mem = node.get("node_allocatable_memory_bytes")
    if allocatable_mem is None:
        allocatable_mem = node.get("memory_allocatable_bytes")
    if allocatable_mem is None:
        allocatable_mem = node.get("memory_allocatable")
    if allocatable_mem is None:
        allocatable_mem = memory_bytes
    return {
        "machineset_name": node.get("machineset_name") or machineset_name_from_node(name),
        "node_capacity_pods": node.get("node_capacity_pods") or node_capacity_pods_for_node(cpu_cores, memory_bytes),
        "node_allocatable_cpu_cores": allocatable_cpu,
        "node_allocatable_memory_bytes": allocatable_mem,
        "instance_type": node.get("instance_type") or "",
    }


class OCPGenerator(AbstractGenerator):
    """Defines a abstract class for generators."""

    # Container column -> namespace column for the per-interval namespace
    # aggregation (#773). Usage avg/min/max are sums over the same interval's
    # emitted container rows, so the namespace row always equals what the ROS
    # pods pass wrote; the namespace extremes are bounds, not sampled peaks.
    _NAMESPACE_SUM_COLUMNS = (
        ("cpu_request_container_sum", "cpu_request_namespace_sum"),
        ("cpu_limit_container_sum", "cpu_limit_namespace_sum"),
        ("cpu_usage_container_avg", "cpu_usage_namespace_avg"),
        ("cpu_usage_container_min", "cpu_usage_namespace_min"),
        ("cpu_usage_container_max", "cpu_usage_namespace_max"),
        ("cpu_throttle_container_avg", "cpu_throttle_namespace_avg"),
        ("cpu_throttle_container_min", "cpu_throttle_namespace_min"),
        ("cpu_throttle_container_max", "cpu_throttle_namespace_max"),
        ("memory_request_container_sum", "memory_request_namespace_sum"),
        ("memory_limit_container_sum", "memory_limit_namespace_sum"),
        ("memory_usage_container_avg", "memory_usage_namespace_avg"),
        ("memory_usage_container_min", "memory_usage_namespace_min"),
        ("memory_usage_container_max", "memory_usage_namespace_max"),
        ("memory_rss_usage_container_avg", "memory_rss_usage_namespace_avg"),
        ("memory_rss_usage_container_min", "memory_rss_usage_namespace_min"),
        ("memory_rss_usage_container_max", "memory_rss_usage_namespace_max"),
    )
    # The accumulator stores one flat list per (interval, namespace) rather than
    # a dict of column names: with the full 17-slot payload the dict measured
    # 896 B per entry against 624 B for the list at 297 600 entries
    # (tracemalloc), and the list keeps the hot path to one ``itemgetter`` call.
    # The pod counter is the slot after the summed columns.
    _NAMESPACE_SUM_SOURCE_COLUMNS = tuple(src for src, _ in _NAMESPACE_SUM_COLUMNS)
    _NAMESPACE_SUM_TARGET_COLUMNS = tuple(dst for _, dst in _NAMESPACE_SUM_COLUMNS)
    _NAMESPACE_SUM_POD_INDEX = len(_NAMESPACE_SUM_TARGET_COLUMNS)
    _NAMESPACE_SUM_SLOTS = _NAMESPACE_SUM_POD_INDEX + 1
    _NAMESPACE_SUM_GETTER = itemgetter(*_NAMESPACE_SUM_SOURCE_COLUMNS)

    def __init__(
        self, start_date, end_date, attributes, ros_ocp_info=False, constant_values_ros_ocp=False, ros_only=False
    ):
        """Initialize the generator."""
        self._nodes = None
        self._attributes = attributes or {}
        self.ros_ocp_info = ros_ocp_info
        self.constant_values_ros_ocp = constant_values_ros_ocp
        self.ros_only = ros_only
        self.hcp_capacity = self._attributes.get("hcp_capacity")
        self.hcp_nodepool = self._attributes.get("nodepool")
        self.hcp_slo = self._attributes.get("slo")
        self.hcp_apitax = self._attributes.get("apitax")
        if attributes:
            self._nodes = attributes.get("nodes")

        super().__init__(start_date, end_date, hour_delta=datetime.timedelta(minutes=59, seconds=59))
        self.apps = [
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
        ]
        self.organizations = [self.fake.word(), self.fake.word(), self.fake.word(), self.fake.word()]
        self.markets = [
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
        ]
        self.versions = [
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
        ]
        self.pod_pvc_map = {}
        self.vm_pod_map = {}
        self.namespace_resource_quota = {}
        self._row_template_cache = {}
        self.cluster_resource_quotas = self._gen_cluster_resource_quotas()
        self.nodes = self._gen_nodes()
        self._load_namespace_resource_quota_configs(self.nodes)
        self.namespaces = self._gen_namespaces(self.nodes)
        self.pods, self.namespace2pods, self.ros_data = self._gen_pods(self.namespaces)

        self.volumes = self._gen_volumes(self.namespaces, self.namespace2pods)
        self.vms, self.namespace2vm = self._gen_virtual_machines(self.namespaces)
        self.gpus = self._gen_gpus()
        self._enrich_ros_data_with_gpus()
        self._assert_pod_identity_maps_consistent()

        # Per-interval namespace sums, accumulated while the ROS pods pass emits
        # container rows (#773). None means "no pods pass has run yet": a direct
        # namespace-only generation then falls back to resolving base values.
        self._ns_interval_sums = None

        ros_reports = {
            OCP_ROS_USAGE: {
                "_generate_hourly_data": self._gen_quarter_hourly_ros_ocp_pods_usage,
                "_update_data": self._update_ros_ocp_pod_data,
            },
            OCP_ROS_NAMESPACE_USAGE: {
                "_generate_hourly_data": self._gen_quarter_hourly_ros_ocp_namespace_usage,
                "_update_data": self._update_ros_ocp_namespace_data,
            },
            OCP_ROS_CLUSTER_QUOTA: {
                "_generate_hourly_data": self._gen_ros_cluster_quota_rows,
                "_update_data": self._update_ros_cluster_quota_data,
            },
        }

        snapshot_report = {
            OCP_SNAPSHOT_INVENTORY: {
                "_generate_hourly_data": self._gen_snapshot_inventory_rows,
                "_update_data": self._update_snapshot_data,
            },
        }

        # HCP fleet-capacity snapshots are management-cluster only: the
        # file is emitted solely when the static YAML carries an
        # hcp_capacity block (attribute-gated, unlike snapshots).
        hcp_capacity_report = {
            OCP_HCP_CAPACITY: {
                "_generate_hourly_data": self._gen_hcp_capacity_rows,
                "_update_data": self._update_hcp_capacity_data,
            },
        }

        # NodePool rollups are management-cluster only: the file is
        # emitted solely when the static YAML carries a nodepool block
        # (attribute-gated, the capacity pattern).
        nodepool_report = {
            OCP_HCP_NODEPOOL: {
                "_generate_hourly_data": self._gen_hcp_nodepool_rows,
                "_update_data": self._update_hcp_nodepool_data,
            },
        }

        # SLO/api-tax rollups: attribute-gated like the others (the
        # capacity pattern). One source value per config = one coherent
        # histogram (the SLO amendment lesson).
        slo_report = {
            OCP_HCP_SLO: {
                "_generate_hourly_data": self._gen_hcp_slo_rows,
                "_update_data": self._update_hcp_slo_data,
            },
        }
        apitax_report = {
            OCP_HCP_APITAX: {
                "_generate_hourly_data": self._gen_hcp_apitax_rows,
                "_update_data": self._update_hcp_apitax_data,
            },
        }

        if self.ros_only:
            # ONLY ROS reports
            self.ocp_report_generation = ros_reports
            if self.ros_ocp_info:
                self.snapshots = self._gen_snapshots()
                self.ocp_report_generation.update(snapshot_report)
                self._register_attribute_gated_reports(nodepool_report, slo_report, apitax_report, hcp_capacity_report)
                if self.volumes:
                    self.ocp_report_generation[OCP_STORAGE_USAGE] = {
                        "_generate_hourly_data": self._gen_hourly_storage_usage,
                        "_update_data": self._update_storage_data,
                    }
        else:
            self.ocp_report_generation = {
                OCP_POD_USAGE: {
                    "_generate_hourly_data": self._gen_hourly_pods_usage,
                    "_update_data": self._update_pod_data,
                },
                OCP_STORAGE_USAGE: {
                    "_generate_hourly_data": self._gen_hourly_storage_usage,
                    "_update_data": self._update_storage_data,
                },
                OCP_NODE_LABEL: {
                    "_generate_hourly_data": self._gen_hourly_node_label_usage,
                    "_update_data": self._update_node_label_data,
                },
                OCP_NAMESPACE_LABEL: {
                    "_generate_hourly_data": self._gen_hourly_namespace_label_usage,
                    "_update_data": self._update_namespace_label_data,
                },
                OCP_VM_USAGE: {
                    "_generate_hourly_data": self._gen_hourly_vm_usage,
                    "_update_data": self._update_vm_data,
                },
                OCP_GPU_USAGE: {
                    "_generate_hourly_data": self._gen_hourly_gpu_usage,
                    "_update_data": self._update_gpu_data,
                },
            }

            if self.ros_ocp_info:
                self.snapshots = self._gen_snapshots()
                self.ocp_report_generation.update(ros_reports)
                self.ocp_report_generation.update(snapshot_report)
                self._register_attribute_gated_reports(nodepool_report, slo_report, apitax_report, hcp_capacity_report)

    @staticmethod
    def timestamp(in_date):
        """Provide timestamp for a date."""
        if not (in_date and isinstance(in_date, datetime.datetime)):
            raise ValueError("in_date must be a date object.")
        return in_date.strftime("%Y-%m-%d %H:%M:%S +0000 UTC")

    def _gen_nodes(self):
        """Create nodes for report."""
        nodes = []
        if self._nodes:
            for item in self._nodes:
                memory_gig = item.get("memory_gig", randint(2, 8))
                memory_bytes = memory_gig * GIGABYTE
                resource_id = str(item.get("resource_id", uuid4().hex[:AWS_RESID_LENGTH]))
                # Handle empty namespaces
                raw_namespaces = item.get("namespaces", {})
                if raw_namespaces is None:
                    raw_namespaces = {}
                # Handle empty namespace
                processed_namespaces = {
                    ns_name: ({} if ns_data is None else ns_data) for ns_name, ns_data in raw_namespaces.items()
                }
                node_name = item.get("node_name", "node_" + self.fake.word())
                cpu_cores = item.get("cpu_cores", randint(2, 16))
                node = {
                    "name": node_name,
                    "cpu_cores": cpu_cores,
                    "memory_bytes": memory_bytes,
                    "resource_id": "i-" + resource_id,
                    "namespaces": processed_namespaces,
                    "node_labels": item.get("node_labels"),
                    "machineset_name": item.get("machineset_name") or machineset_name_from_node(node_name),
                    "node_capacity_pods": item.get("node_capacity_pods")
                    or node_capacity_pods_for_node(cpu_cores, memory_bytes),
                    "node_allocatable_cpu_cores": item.get("node_allocatable_cpu_cores", item.get("cpu_allocatable")),
                    "node_allocatable_memory_bytes": item.get(
                        "node_allocatable_memory_bytes",
                        item.get("memory_allocatable_bytes", item.get("memory_allocatable")),
                    ),
                    "instance_type": item.get("instance_type") or "",
                    # Reliability signals for ROS codes 86/87 (#683): node-level
                    # pressure flags stamped on every container row of the node.
                    "node_pressure_memory": item.get("node_pressure_memory", 0),
                    "node_pressure_disk": item.get("node_pressure_disk", 0),
                    "node_pressure_pid": item.get("node_pressure_pid", 0),
                }
                nodes.append(node)
        else:
            num_nodes = randint(2, 6)
            seeded_labels = {"node-role.kubernetes.io/master": [""], "node-role.kubernetes.io/infra": [""]}
            for _ in range(num_nodes):
                memory_gig = randint(2, 8)
                memory_bytes = memory_gig * GIGABYTE
                node_name = "node_" + self.fake.word()
                cpu_cores = randint(2, 16)
                node = {
                    "name": node_name,
                    "cpu_cores": cpu_cores,
                    "memory_bytes": memory_bytes,
                    "resource_id": "i-" + uuid4().hex[:AWS_RESID_LENGTH],
                    "node_labels": self._gen_openshift_labels(seeding=seeded_labels),
                    **ros_node_metadata({"name": node_name, "cpu_cores": cpu_cores, "memory_bytes": memory_bytes}),
                }
                nodes.append(node)
        return nodes

    def _load_namespace_resource_quota_configs(self, nodes):
        """Load optional per-namespace ResourceQuota used values from static report YAML."""
        for node in nodes:
            for ns_name, ns_data in (node.get("namespaces") or {}).items():
                if not ns_data:
                    continue
                quota = ns_data.get("resource_quota")
                if quota:
                    self.namespace_resource_quota[ns_name] = quota

    def _gen_cluster_resource_quotas(self):
        """Build ClusterResourceQuota definitions from static YAML or defaults."""
        if self._attributes and "cluster_resource_quotas" in self._attributes:
            return self._cluster_resource_quotas_from_static(self._attributes["cluster_resource_quotas"])
        return [self._default_cluster_resource_quota(name) for name in DEFAULT_CLUSTER_RESOURCE_QUOTA_NAMES]

    @staticmethod
    def _default_cluster_resource_quota(name):
        """Randomized hard limits for a default team CRQ."""
        cpu_request_hard = randint(10, 50)
        memory_request_hard_gig = randint(20, 100)
        return {
            "name": name,
            "cpu_request_hard": cpu_request_hard,
            "cpu_limit_hard": cpu_request_hard * 2,
            "memory_request_hard_gig": memory_request_hard_gig,
            "memory_limit_hard_gig": memory_request_hard_gig * 2,
        }

    # Keys `cluster_quota_hard_and_used_values` understands. Copying by key
    # presence (not truthiness) keeps explicit zeros such as a disabled
    # object-count quota, and dropping a key here silently replaces the
    # supplied value with a synthetic default (issue #774).
    _STATIC_CLUSTER_QUOTA_KEYS = (
        "cpu_request_hard",
        "cpu_limit_hard",
        "cpu_request_used",
        "cpu_limit_used",
        "memory_request_hard",
        "memory_limit_hard",
        "memory_request_used",
        "memory_limit_used",
        "memory_request_hard_gig",
        "memory_limit_hard_gig",
        "memory_request_used_gig",
        "memory_limit_used_gig",
        "storage_request_hard",
        "storage_request_used",
        "storage_request_hard_gig",
        "storage_request_used_gig",
        "pods_hard",
        "pods_used",
        "object_count_hard",
        "object_count_used",
        "namespaces",
    )

    def _cluster_resource_quotas_from_static(self, static_quotas):
        """Normalize cluster_resource_quotas entries from static report YAML."""
        quotas = []
        for entry in static_quotas:
            name = entry.get("name") or entry.get("cluster_quota_name")
            if not name:
                continue
            quota = {"name": name}
            for key in self._STATIC_CLUSTER_QUOTA_KEYS:
                if key in entry:
                    quota[key] = entry[key]
            quotas.append(quota)
        return quotas

    def _gen_namespaces(self, nodes):
        """Create namespaces on specific nodes and keep relationship.

        Returns a list of (namespace_name, node) tuples.  Using a list instead
        of a dict is intentional: the same namespace name can appear on multiple
        nodes (e.g. in a static YAML that schedules the "kube-system" namespace
        on every node).  A dict keyed by namespace name silently drops all but
        the last node, which causes pods, volumes, and VMs defined on earlier
        nodes to be lost.

        See https://github.com/pgarciaq/ros-ocp-backend/issues/254
        """
        namespaces = []
        for node in nodes:
            if node.get("namespaces"):
                for name in node.get("namespaces"):
                    namespaces.append((name, node))
            else:
                num_namespaces = randint(2, 12)
                for _ in range(num_namespaces):
                    namespace_suffix = choice(("ci", "qa", "prod", "proj", "dev", "staging"))
                    namespace = self.fake.word() + "_" + namespace_suffix
                    namespaces.append((namespace, node))
        return namespaces

    def _gen_openshift_labels(self, seeding=None):
        """Create pod labels for output data."""
        seeded_labels = {
            "environment": ["dev", "ci", "qa", "stage", "prod"],
            "app": self.apps,
            "organization": self.organizations,
            "market": self.markets,
            "version": self.versions,
        }
        if seeding:
            seeded_labels = seeding
        gen_label_keys = [
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
            self.fake.word(),
        ]
        all_label_keys = list(seeded_labels.keys()) + gen_label_keys
        num_labels = randint(2, len(all_label_keys))
        chosen_label_keys = choices(all_label_keys, k=num_labels)

        labels = {}
        for label_key in chosen_label_keys:
            label_value = self.fake.word()
            if label_key in seeded_labels:
                label_value = choice(seeded_labels[label_key])
            labels[f"label_{label_key}"] = label_value

        return "|".join(f"{key}:{value}" for key, value in labels.items())

    def _gen_specific_pod(self, node, namespace, specified_pod):
        pod_name = specified_pod.get("pod_name", self.fake.word())

        cpu_cores = node.get("cpu_cores")
        memory_bytes = node.get("memory_bytes")

        cpu_limit = min(specified_pod.get("cpu_limit", cpu_cores), cpu_cores)
        cpu_request = min(specified_pod.get("cpu_request", round(uniform(0.02, cpu_limit), 5)), cpu_limit)
        cpu_usage = specified_pod.get("cpu_usage", {})
        cpu_usage = self._clamp_usage_dict(cpu_usage, cpu_limit)
        cpu_usage = self._pre_parse_usage_dates(cpu_usage)

        memory_gig = memory_bytes / GIGABYTE
        mem_limit_gig = min(specified_pod.get("mem_limit_gig", memory_gig), memory_gig)
        mem_request_gig = min(specified_pod.get("mem_request_gig", round(uniform(25.0, 80.0), 2)), mem_limit_gig)
        memory_usage_gig = specified_pod.get("mem_usage_gig", {})
        memory_usage_gig = self._clamp_usage_dict(memory_usage_gig, mem_limit_gig)
        memory_usage_gig = self._pre_parse_usage_dates(memory_usage_gig)

        pod = {
            "namespace": namespace,
            "node": node.get("name"),
            "resource_id": node.get("resource_id"),
            "pod": pod_name,
            "node_capacity_cpu_cores": cpu_cores,
            "node_capacity_cpu_core_seconds": cpu_cores * HOUR,
            "node_capacity_memory_bytes": memory_bytes,
            "node_capacity_memory_byte_seconds": memory_bytes * HOUR,
            "cpu_request": cpu_request,
            "cpu_limit": cpu_limit,
            "mem_request_gig": mem_request_gig,
            "mem_limit_gig": mem_limit_gig,
            "pod_labels": specified_pod.get("labels", None),
            "cpu_usage": cpu_usage,
            "mem_usage_gig": memory_usage_gig,
            "pod_seconds": specified_pod.get("pod_seconds"),
        }

        owner_name, owner_kind, workload, workload_type = get_owner_workload(pod_name, specified_pod.get("workload"))

        cpu_usage_avg, cpu_usage_min, cpu_usage_max = generate_randomized_ros_usage(
            cpu_usage, cpu_limit, generate_constant_value=self.constant_values_ros_ocp
        )
        memory_usage_gig_avg, memory_usage_gig_min, memory_usage_gig_max = generate_randomized_ros_usage(
            memory_usage_gig, mem_limit_gig, generate_constant_value=self.constant_values_ros_ocp
        )
        if self.constant_values_ros_ocp:
            memory_rss_ratio = 1 / round(1, 2)
        else:
            memory_rss_ratio = 1 / round(uniform(1.01, 1.9), 2)
        cpu_throttle = choices([0, round(cpu_usage_avg / randint(10, 20), 5)], weights=(3, 1))[0]

        ros_pod = {
            "namespace": namespace,
            "node": node.get("name"),
            "resource_id": node.get("resource_id"),
            "node_capacity_cpu_cores": cpu_cores,
            "node_capacity_memory_bytes": memory_bytes,
            **ros_node_metadata(node),
            "pod": pod_name,
            "container_name": pod_name,
            "owner_name": owner_name,
            "owner_kind": owner_kind,
            "workload": workload,
            "workload_type": workload_type,
            "image_name": f"{self.fake.word()}-{self.fake.word()}",
            "cpu_request_container_avg": cpu_request,
            "cpu_request_container_sum": cpu_request,
            "cpu_limit_container_avg": cpu_limit,
            "cpu_limit_container_sum": cpu_limit,
            "cpu_usage_container_avg": cpu_usage_avg,
            "cpu_usage_container_min": cpu_usage_min,
            "cpu_usage_container_max": cpu_usage_max,
            "cpu_usage_container_sum": cpu_usage_avg,
            "cpu_throttle_container_avg": cpu_throttle,
            "cpu_throttle_container_max": cpu_throttle,
            "cpu_throttle_container_min": cpu_throttle,
            "cpu_throttle_container_sum": cpu_throttle,
            "memory_request_container_avg": round(mem_request_gig * GIGABYTE),
            "memory_request_container_sum": round(mem_request_gig * GIGABYTE),
            "memory_limit_container_avg": round(mem_limit_gig * GIGABYTE),
            "memory_limit_container_sum": round(mem_limit_gig * GIGABYTE),
            "memory_usage_container_avg": round(memory_usage_gig_avg * GIGABYTE),
            "memory_usage_container_min": round(memory_usage_gig_min * GIGABYTE),
            "memory_usage_container_max": round(memory_usage_gig_max * GIGABYTE),
            "memory_usage_container_sum": round(memory_usage_gig_avg * GIGABYTE),
            "memory_rss_usage_container_avg": round(memory_usage_gig_avg * memory_rss_ratio * GIGABYTE),
            "memory_rss_usage_container_min": round(memory_usage_gig_min * memory_rss_ratio * GIGABYTE),
            "memory_rss_usage_container_max": round(memory_usage_gig_max * memory_rss_ratio * GIGABYTE),
            "memory_rss_usage_container_sum": round(memory_usage_gig_avg * memory_rss_ratio * GIGABYTE),
            "oom_count": specified_pod.get("oom_count", choices([0, randint(1, 3)], weights=(9, 1))[0]),
            # Reliability signals for ROS codes 86/87 (#683): per-row restart
            # count (backend sums across the window) and node-level pressure
            # flags stamped on every row of a pressured node. Static YAML
            # only, zero defaults — no randomized background.
            "restart_count": specified_pod.get("restart_count", 0),
            "node_pressure_memory": node.get("node_pressure_memory", 0),
            "node_pressure_disk": node.get("node_pressure_disk", 0),
            "node_pressure_pid": node.get("node_pressure_pid", 0),
            "workload_pod_count": specified_pod.get(
                "replica_count", choices([1, 2, 3, 4, 5], weights=(3, 3, 2, 1, 1))[0]
            ),
            "desired_replicas": specified_pod.get(
                "replica_count", choices([1, 2, 3, 4, 5], weights=(3, 3, 2, 1, 1))[0]
            ),
            "available_replicas": max(
                1,
                specified_pod.get("replica_count", choices([1, 2, 3, 4, 5], weights=(3, 3, 2, 1, 1))[0])
                - choices([0, 1], weights=(9, 1))[0],
            ),
        }
        return pod_name, pod, ros_pod

    def _gen_pods(self, namespaces):
        """Create pods on specific namespaces and keep relationship."""
        pods = {}
        ros_ocp_data_pods = {}
        namespace2pod = defaultdict(list)
        for namespace, node in namespaces:
            if node.get("namespaces"):
                specified_pods = node.get("namespaces").get(namespace).get("pods") or []
                for specified_pod in specified_pods:
                    pod_name, pod, ros_pod = self._gen_specific_pod(node, namespace, specified_pod)
                    key = pod_key(namespace, pod_name)
                    if key in pods:
                        raise ValueError(
                            f"duplicate pod identity {key!r}: pod {pod_name!r} in namespace {namespace!r} "
                            f"is declared on nodes {pods[key].get('node')!r} and {node.get('name')!r}"
                        )
                    namespace2pod[namespace].append(pod_name)
                    pods[key] = pod
                    ros_ocp_data_pods[key] = ros_pod

                    # add pods that are labeled as a VM to the list of VMs
                    if vm := get_vm_from_label(specified_pod.get("labels", "")):
                        vms = node["namespaces"][namespace].get("virtual_machines") or []
                        vm_names = {v.get("vm_name") for v in vms}
                        # #821: VM names are namespace-scoped, so the map key
                        # must be too - otherwise a/db overwrites b/db (#775).
                        vm_key = pod_key(namespace, vm)
                        if vm_key not in self.vm_pod_map:
                            self.vm_pod_map[vm_key] = key
                        if vm in vm_names:
                            continue
                        pod_copy = copy.deepcopy(specified_pod)
                        pod_copy["vm_name"] = vm
                        if vm_seconds := pod_copy.get("pod_seconds"):
                            pod_copy["vm_seconds"] = vm_seconds
                        vms.append(pod_copy)
                        node["namespaces"][namespace]["virtual_machines"] = vms
            else:
                num_pods = randint(2, 20)
                for _ in range(num_pods):
                    pod_suffix = "".join(choices(ascii_lowercase, k=5))
                    pod_type = choice(("build", "deploy", pod_suffix))
                    # #860: suffix a repeated draw instead of overwriting the
                    # earlier pod's row; `pods` covers every namespace and node.
                    pod_name = unique_identity(namespace, f"{self.fake.word()}_{pod_type}", pods)
                    key = pod_key(namespace, pod_name)
                    namespace2pod[namespace].append(pod_name)
                    cpu_cores = node.get("cpu_cores")
                    cpu_limit = round(uniform(0.02, cpu_cores), 5)
                    cpu_request = round(uniform(0.02, cpu_limit), 5)
                    memory_bytes = node.get("memory_bytes")
                    memory_gig = memory_bytes / GIGABYTE
                    mem_limit_gig = round(uniform(25.0, memory_gig), 2)
                    mem_request_gig = round(uniform(25.0, mem_limit_gig), 2)

                    pods[key] = {
                        "namespace": namespace,
                        "node": node.get("name"),
                        "resource_id": node.get("resource_id"),
                        "pod": pod_name,
                        "node_capacity_cpu_cores": cpu_cores,
                        "node_capacity_cpu_core_seconds": cpu_cores * HOUR,
                        "node_capacity_memory_bytes": memory_bytes,
                        "node_capacity_memory_byte_seconds": memory_bytes * HOUR,
                        "cpu_request": cpu_request,
                        "cpu_limit": cpu_limit,
                        "mem_request_gig": mem_request_gig,
                        "mem_limit_gig": mem_limit_gig,
                        "pod_labels": self._gen_openshift_labels(),
                    }
                    owner_name, owner_kind, workload, workload_type = get_owner_workload(pod_name)
                    cpu_usage_avg, cpu_usage_min, cpu_usage_max = generate_randomized_ros_usage(
                        {}, cpu_limit, generate_constant_value=self.constant_values_ros_ocp
                    )
                    memory_usage_gig_avg, memory_usage_gig_min, memory_usage_gig_max = generate_randomized_ros_usage(
                        {}, mem_limit_gig, generate_constant_value=self.constant_values_ros_ocp
                    )
                    memory_rss_ratio = 1 / round(uniform(1.01, 1.9), 2)
                    cpu_throttle = choices([0, round(cpu_usage_avg / randint(10, 20), 5)], weights=(3, 1))[0]

                    ros_ocp_data_pods[key] = {
                        "namespace": namespace,
                        "node": node.get("name"),
                        "resource_id": node.get("resource_id"),
                        "node_capacity_cpu_cores": cpu_cores,
                        "node_capacity_memory_bytes": memory_bytes,
                        **ros_node_metadata(node),
                        "pod": pod_name,
                        "container_name": pod_name,
                        "owner_name": owner_name,
                        "owner_kind": owner_kind,
                        "workload": workload,
                        "workload_type": workload_type,
                        "image_name": f"{self.fake.word()}-{self.fake.word()}",
                        "cpu_request_container_avg": cpu_request,
                        "cpu_request_container_sum": cpu_request,
                        "cpu_limit_container_avg": cpu_limit,
                        "cpu_limit_container_sum": cpu_limit,
                        "cpu_usage_container_avg": cpu_usage_avg,
                        "cpu_usage_container_min": cpu_usage_min,
                        "cpu_usage_container_max": cpu_usage_max,
                        "cpu_usage_container_sum": cpu_usage_avg,
                        "cpu_throttle_container_avg": cpu_throttle,
                        "cpu_throttle_container_max": cpu_throttle,
                        "cpu_throttle_container_min": cpu_throttle,
                        "cpu_throttle_container_sum": cpu_throttle,
                        "memory_request_container_avg": round(mem_request_gig * GIGABYTE),
                        "memory_request_container_sum": round(mem_request_gig * GIGABYTE),
                        "memory_limit_container_avg": round(mem_limit_gig * GIGABYTE),
                        "memory_limit_container_sum": round(mem_limit_gig * GIGABYTE),
                        "memory_usage_container_avg": round(memory_usage_gig_avg * GIGABYTE),
                        "memory_usage_container_min": round(memory_usage_gig_min * GIGABYTE),
                        "memory_usage_container_max": round(memory_usage_gig_max * GIGABYTE),
                        "memory_usage_container_sum": round(memory_usage_gig_avg * GIGABYTE),
                        "memory_rss_usage_container_avg": round(memory_usage_gig_avg * memory_rss_ratio * GIGABYTE),
                        "memory_rss_usage_container_min": round(memory_usage_gig_min * memory_rss_ratio * GIGABYTE),
                        "memory_rss_usage_container_max": round(memory_usage_gig_max * memory_rss_ratio * GIGABYTE),
                        "memory_rss_usage_container_sum": round(memory_usage_gig_avg * memory_rss_ratio * GIGABYTE),
                        "oom_count": choices([0, randint(1, 3)], weights=(9, 1))[0],
                        "workload_pod_count": (wpc := choices([1, 2, 3, 4, 5], weights=(3, 3, 2, 1, 1))[0]),
                        "desired_replicas": wpc,
                        "available_replicas": max(1, wpc - choices([0, 1], weights=(9, 1))[0]),
                        # Reliability signals default to zero here: no randomized
                        # background pressure/restarts (#683).
                        "restart_count": 0,
                        "node_pressure_memory": 0,
                        "node_pressure_disk": 0,
                        "node_pressure_pid": 0,
                    }

        return pods, namespace2pod, ros_ocp_data_pods

    def _gen_specific_volume(self, node, namespace, specified_volume):
        storage_class_default, csi_default = get_storage_class_and_driver()
        volume = specified_volume.get("volume_name", f"pv-{self.fake.word()}")
        volume_request_gig = specified_volume.get("volume_request_gig") or 100
        volume_request = volume_request_gig * GIGABYTE
        specified_vol_claims = specified_volume.get("volume_claims", [])
        volume_claims = {}
        total_claims = 0
        for specified_vc in specified_vol_claims:
            if volume_request - total_claims <= GIGABYTE:
                break
            vol_claim = specified_vc.get("volume_claim_name", self.fake.word())
            pod = specified_vc.get("pod_name")
            claim_capacity = specified_vc.get("capacity_gig", volume_request_gig) * GIGABYTE
            usage_gig = specified_vc.get("volume_claim_usage_gig")
            if usage_gig:
                cap_gig = claim_capacity / GIGABYTE
                usage_gig = {k: min(v, cap_gig) for k, v in usage_gig.items()}
                usage_gig = self._pre_parse_usage_dates(usage_gig)
            volume_claims[vol_claim] = {
                "namespace": namespace,
                "volume": volume,
                "labels": specified_vc.get("labels", None),
                "capacity": claim_capacity,
                "pod": pod,
                # #859: the real producer stamps vm_name on VM-backed storage
                # rows (koku-metrics-operator vmNameForStoragePod resolves a
                # virt-launcher-mounted claim to its VM); synthesized VM
                # claims pass it through so the PVC-detail VM attribution
                # populates. Pod-backed claims leave it unset ("" downstream).
                "vm_name": specified_vc.get("vm_name"),
                "volume_claim_usage_gig": usage_gig,
            }
            total_claims += claim_capacity
            if total_claims > volume_request:
                raise ValueError(f"Total claims {total_claims} is greater than volume request {volume_request}")
            if pod:
                # #837: one pod may mount several claims (rootdisk + data), so the
                # map keeps every claim bound to it in declaration order. A single
                # assignment lost all but the last, which made a VM's PVC identity
                # and capacity depend on volume declaration order.
                self.pod_pvc_map.setdefault(pod_key(namespace, pod), []).append(vol_claim)
        return volume, {
            "node": node.get("name"),
            "namespace": namespace,
            "volume": volume,
            "storage_class": specified_volume.get("storage_class", storage_class_default),
            "csi_driver": specified_volume.get("csi_driver", csi_default),
            "csi_volume_handle": specified_volume.get("csi_volume_handle", f"vol-{uuid4().hex[:AWS_RESID_LENGTH]}"),
            "volume_request": volume_request,
            "labels": specified_volume.get("labels", None),
            "volume_claims": volume_claims,
        }

    def _gen_volumes(self, namespaces, namespace2pods):  # noqa: C901
        """Create volumes on specific namespaces and keep relationship."""
        volumes = []
        # #837: a PVC name is unique within its namespace, so the same declared
        # claim name on two volumes (same node or across the namespace's nodes)
        # cannot be represented in a cluster. Tracked per generator, because the
        # static branch below is entered once per (namespace, node) pair.
        declared_claims = {}
        for namespace, node in namespaces:
            if node.get("namespaces"):
                specified_volumes = node.get("namespaces").get(namespace).get("volumes", [])
                for specified_volume in specified_volumes:
                    for specified_vc in specified_volume.get("volume_claims") or []:
                        claim_name = (specified_vc or {}).get("volume_claim_name")
                        if not claim_name:
                            continue
                        key = pod_key(namespace, claim_name)
                        if key in declared_claims:
                            raise ValueError(
                                f"duplicate claim identity {key!r}: claim {claim_name!r} in namespace "
                                f"{namespace!r} is declared on volumes "
                                f"{declared_claims[key]!r} and {specified_volume.get('volume_name')!r}"
                            )
                        declared_claims[key] = specified_volume.get("volume_name")
                    volume_name, volume = self._gen_specific_volume(node, namespace, specified_volume)
                    volumes.append({volume_name: volume})
            else:
                num_volumes = randint(1, 3)
                num_vol_claims = randint(1, 2)
                for _ in range(num_volumes):
                    vol_suffix = "".join(choices(ascii_lowercase, k=10))
                    volume = "pv" + "-" + vol_suffix
                    vol_request_gig = round(uniform(25.0, 80.0), 2)
                    vol_request = vol_request_gig * GIGABYTE
                    volume_claims = {}
                    total_claims = 0
                    for _ in range(num_vol_claims):
                        if vol_request - total_claims <= GIGABYTE:
                            break
                        vol_claim = self.fake.word()
                        pod = choice(namespace2pods[namespace])
                        claim_capacity = round(uniform(1.0, (vol_request_gig - total_claims / GIGABYTE)), 2) * GIGABYTE
                        volume_claims[vol_claim] = {
                            "namespace": namespace,
                            "volume": volume,
                            "labels": self._gen_openshift_labels(),
                            "capacity": claim_capacity,
                            "pod": pod,
                        }
                        total_claims += claim_capacity
                        self.pod_pvc_map.setdefault(pod_key(namespace, pod), []).append(vol_claim)
                    storage_class_default, csi_default = get_storage_class_and_driver()
                    volumes.append(
                        {
                            volume: {
                                "namespace": namespace,
                                "node": node.get("name"),
                                "volume": volume,
                                "storage_class": storage_class_default,
                                "csi_driver": csi_default,
                                "csi_volume_handle": f"vol-{uuid4().hex[:AWS_RESID_LENGTH]}",
                                "volume_request": vol_request,
                                "labels": self._gen_openshift_labels(),
                                "volume_claims": volume_claims,
                            }
                        }
                    )
        return volumes

    def get_specific_pvc_from_pod(self, *, namespace, pod_name, claim_name="", strict=True):
        """Return (claim_name, claim) for a pod, resolved within its namespace.

        ``claim_name`` lets a declared VM name the claim it mounts; ``strict``
        makes an ambiguous pod (several claims, none named) fail loudly instead
        of picking one. Random-mode VMs pass ``strict=False``: their names are
        draws, so a loud failure there would abort legitimate runs (#775's rule).
        """
        claims = self.pod_pvc_map.get(pod_key(namespace, pod_name)) or []
        if not claims:
            return "", {}
        if claim_name:
            if claim_name not in claims:
                # #837: a declared claim the pod does not mount is a typo. Static
                # reports must say so, because the alternative is a VM emitted with
                # no disk at all — the silent wrong answer this issue is about.
                if strict:
                    raise ValueError(
                        f"declared claim {claim_name!r} is not bound to pod "
                        f"{pod_key(namespace, pod_name)!r}; bound claims: {', '.join(sorted(claims))}"
                    )
                return "", {}
            resolved = claim_name
        elif len(claims) == 1:
            resolved = claims[0]
        elif strict:
            # #837: two claims bound to one pod with nothing to choose between
            # them is a declaration gap, not something to guess at.
            raise ValueError(
                f"ambiguous claim for pod {pod_key(namespace, pod_name)!r}: "
                f"{len(claims)} claims are bound to it ({', '.join(sorted(claims))}); "
                "declare volume_claim_name on the VM to select one"
            )
        else:
            resolved = claims[0]
        for volume in self.volumes:
            for vol_name, vol in volume.items():
                # #830 (V16-06): the claim NAME is not unique across
                # namespaces — two namespaces may each carry a claim named
                # "data". A name match in another namespace is skipped, not
                # returned: the scan continues until the requested
                # namespace's own claim is found, so capacity attribution
                # (and the VM disk capacity derived from it) never flips
                # with volume declaration order.
                if (specific_pvc := vol["volume_claims"].get(resolved)) and specific_pvc["namespace"] == namespace:
                    return resolved, specific_pvc
        return "", {}

    def get_vm_disk(self, *, specified_vc=None, pod_name="", namespace="", static_report=False):
        specified_vc = specified_vc or {}
        vm_disk = {
            "vm_device": specified_vc.get("vol_device") or "rootdisk",
            "vm_volume_mode": specified_vc.get("volume_mode") or "Block",
        }
        if _pod_name := specified_vc.get("pod_name") or pod_name:
            pvc_name, pvc = self.get_specific_pvc_from_pod(
                namespace=namespace,
                pod_name=_pod_name,
                claim_name=specified_vc.get("volume_claim_name", ""),
                strict=static_report,
            )
            if pvc_name and pvc:
                vm_disk |= {
                    "vm_persistentvolumeclaim_name": pvc_name,
                    "vc_capacity": pvc["capacity"],
                }
                return vm_disk
            if static_report:
                return {}
        vm_disk |= {
            "vm_persistentvolumeclaim_name": specified_vc.get("volume_claim_name", FAKER.word()),
            "vc_capacity": specified_vc.get("capacity_gig", randint(30, 50)) * GIGABYTE,
        }
        return vm_disk

    def _gen_virtual_machines(self, namespaces):  # noqa: C901
        """Create vms on specific namespaces and keep relationship."""
        vms = {}
        namespace2vm = {}
        vm_to_node = {}
        for namespace, node in namespaces:
            if namespace not in namespace2vm:
                namespace2vm[namespace] = []
            if node.get("namespaces"):
                specified_vms = node.get("namespaces").get(namespace).get("virtual_machines") or []
                for specified_vm in specified_vms:
                    vm = specified_vm.get("vm_name", self.fake.word())
                    vm_key = pod_key(namespace, vm)
                    if vm_key in vms:
                        raise ValueError(
                            f"duplicate vm identity {vm_key!r}: vm {vm!r} in namespace {namespace!r} "
                            f"is declared on nodes {vms[vm_key].get('node')!r} and {node.get('name')!r}"
                        )
                    namespace2vm[namespace].append(vm)
                    cpu_cores = node.get("cpu_cores")
                    memory_bytes = node.get("memory_bytes")

                    cpu_limit_cores = min(specified_vm.get("cpu_limit", cpu_cores), cpu_cores)
                    cpu_request_cores = min(
                        specified_vm.get("cpu_request", round(uniform(0.02, cpu_limit_cores), 5)),
                        cpu_limit_cores,
                    )
                    cpu_request_sockets = min(
                        specified_vm.get("cpu_request_sockets", round(uniform(0.02, cpu_limit_cores), 5)),
                        cpu_limit_cores,
                    )
                    cpu_request_threads = min(
                        specified_vm.get("cpu_request_threads", round(uniform(0.02, cpu_limit_cores), 5)),
                        cpu_limit_cores,
                    )
                    cpu_usage = specified_vm.get("cpu_usage", {})
                    cpu_usage = {k: min(v, cpu_limit_cores) for k, v in cpu_usage.items()}
                    cpu_usage = self._pre_parse_usage_dates(cpu_usage)

                    memory_gig = memory_bytes / GIGABYTE
                    mem_limit_gig = min(specified_vm.get("mem_limit_gig", memory_gig), memory_gig)
                    mem_request_gig = min(
                        specified_vm.get("mem_request_gig", round(uniform(25.0, 80.0), 2)), mem_limit_gig
                    )
                    memory_usage_gig = specified_vm.get("mem_usage_gig", {})
                    memory_usage_gig = {k: min(v, mem_limit_gig) * GIGABYTE for k, v in memory_usage_gig.items()}
                    memory_usage_gig = self._pre_parse_usage_dates(memory_usage_gig)
                    vms[vm_key] = (
                        {
                            "node": node.get("name"),
                            "resource_id": node.get("resource_id"),
                            "namespace": namespace,
                            "vm_name": vm,
                            "vm_cpu_limit_cores": cpu_limit_cores,
                            "vm_cpu_request_cores": cpu_request_cores,
                            "vm_cpu_request_sockets": cpu_request_sockets,
                            "vm_cpu_request_threads": cpu_request_threads,
                            "cpu_usage": cpu_usage,
                            "vm_memory_request_bytes": mem_request_gig * GIGABYTE,
                            "vm_memory_limit_bytes": mem_limit_gig * GIGABYTE,
                            "mem_usage_gig": memory_usage_gig,
                            "vm_labels": specified_vm.get("labels", None),
                            "vm_seconds": specified_vm.get("vm_seconds"),
                        }
                        | get_vm_instance(vm=specified_vm)
                        | self.get_vm_disk(specified_vc=specified_vm, namespace=namespace, static_report=True)
                    )
                    vm_to_node[vm_key] = node

            else:
                num_vms = randint(2, 20)
                for _ in range(num_vms):
                    vm_suffix = "".join(choices(ascii_lowercase, k=5))
                    vm_type = choice(("build", "deploy", vm_suffix))
                    # #860: a repeated draw used to overwrite the earlier VM in
                    # `vms` while `namespace2vm` kept both names, so one VM's
                    # rows vanished and the duplicate still synthesized its pod.
                    vm = unique_identity(namespace, f"{self.fake.word()}_{vm_type}", vms)
                    vm_key = pod_key(namespace, vm)
                    namespace2vm[namespace].append(vm)
                    cpu_cores = node.get("cpu_cores")
                    cpu_limit_cores = round(uniform(0.02, cpu_cores), 5)
                    cpu_request_cores = round(uniform(0.02, cpu_limit_cores), 5)
                    cpu_request_sockets = round(uniform(0.02, cpu_limit_cores), 5)
                    cpu_request_threads = round(uniform(0.02, cpu_limit_cores), 5)
                    memory_bytes = node.get("memory_bytes")
                    memory_gig = memory_bytes / GIGABYTE
                    mem_limit_gig = round(uniform(25.0, memory_gig), 2)
                    mem_request_gig = round(uniform(25.0, mem_limit_gig), 2)

                    vms[vm_key] = (
                        {
                            "node": node.get("name"),
                            "resource_id": node.get("resource_id"),
                            "namespace": namespace,
                            "vm_name": vm,
                            "vm_cpu_limit_cores": cpu_limit_cores,
                            "vm_cpu_request_cores": cpu_request_cores,
                            "vm_cpu_request_sockets": cpu_request_sockets,
                            "vm_cpu_request_threads": cpu_request_threads,
                            "vm_memory_request_bytes": mem_request_gig * GIGABYTE,
                            "vm_memory_limit_bytes": mem_limit_gig * GIGABYTE,
                            "vm_labels": self._gen_openshift_labels(),
                        }
                        | get_vm_instance()
                        | self.get_vm_disk(pod_name=vm, namespace=namespace)
                    )
                    vm_to_node[vm_key] = node

        # #821: a VM pod label names a VM *in its own namespace*, so the set of
        # pod-backed VMs is namespace-qualified too - a virt-launcher pod for
        # a/db must not make b/db look pod-backed.
        vms_defined_in_pod_labels = {
            pod_key(pod["namespace"], label)
            for pod in self.pods.values()
            if (label := get_vm_from_label(pod.get("pod_labels")))
        }
        for namespace, vm_names in namespace2vm.items():
            for vm in vm_names:
                vm_key = pod_key(namespace, vm)
                node = vm_to_node[vm_key]
                vm_copy = copy.deepcopy(vms[vm_key])
                if vm_key not in vms_defined_in_pod_labels or vm_key not in self.vm_pod_map:
                    # create pod corresponding to VM since it does not exist.
                    # #860: this pod shares the namespace with regular pods
                    # drawn from the same name pool, so it must not take an
                    # identity one of them already owns - the map write below
                    # would replace that pod's data and duplicate the list.
                    pod_name = unique_identity(namespace, vm, self.pods)
                    vm_copy["pod_name"] = pod_name
                    vm_copy["labels"] = f"label_vm_kubevirt_io_name:{vm}"
                    if pod_seconds := vm_copy.get("vm_seconds"):
                        vm_copy["pod_seconds"] = pod_seconds
                    pod_name, pod, ros_pod = self._gen_specific_pod(node, namespace, vm_copy)
                    key = pod_key(namespace, pod_name)
                    self.pods[key] = pod
                    self.ros_data[key] = ros_pod
                    self.namespace2pods[namespace].append(pod_name)
                vcm = vm_copy.get("vm_persistentvolumeclaim_name")
                # #838: pod_pvc_map values are claim NAMES (a list per pod since
                # #837, because one pod may mount several claims), unique only
                # within a namespace, so membership must be asked per namespace —
                # a same-named claim in another namespace must not suppress this
                # VM's volume synthesis. Keys are pod_key(namespace, pod) and
                # Kubernetes DNS labels cannot contain "/", so the prefix split
                # is unambiguous (#775).
                if vcm and not any(
                    key.split("/", 1)[0] == namespace and vcm in mapped for key, mapped in self.pod_pvc_map.items()
                ):
                    specified_volume = {
                        "volume_claims": [
                            {
                                "pod_name": vm,
                                # #859: the synthesized claim is the VM's disk —
                                # carry the VM's name onto the storage row.
                                "vm_name": vm,
                                "volume_claim_name": vcm,
                                "capacity_gig": vm_copy["vc_capacity"] / GIGABYTE,
                            }
                        ]
                    }
                    volume_name, volume = self._gen_specific_volume(node, namespace, specified_volume)
                    self.volumes.append({volume_name: volume})

        return vms, namespace2vm

    def _init_data_row(self, start, end, **kwargs):  # noqa: C901
        """Create a row of data with placeholder for all headers."""
        if not (start and end):
            raise ValueError("start and end must be date objects.")
        if not isinstance(start, datetime.datetime):
            raise ValueError("start must be a date object.")
        if not isinstance(end, datetime.datetime):
            raise ValueError("end must be a date object.")

        report_type = kwargs.get(REPORT_TYPE)
        cache_key = (report_type, start.year, start.month)
        template = self._row_template_cache.get(cache_key)
        if template is None:
            bill_begin = start.replace(microsecond=0, second=0, minute=0, hour=0, day=1)
            bill_end = AbstractGenerator.next_month(bill_begin)
            template = {}
            for column in OCP_REPORT_TYPE_TO_COLS[report_type]:
                template[column] = ""
                if column == "report_period_end":
                    template[column] = OCPGenerator.timestamp(bill_end)
                elif column == "report_period_start":
                    template[column] = OCPGenerator.timestamp(bill_begin)
            self._row_template_cache[cache_key] = template
        return template.copy()

    def _add_common_usage_info(self, row, start, end, **kwargs):
        """Add common usage information."""
        row["interval_start"] = OCPGenerator.timestamp(start)
        row["interval_end"] = OCPGenerator.timestamp(end)
        return row

    @staticmethod
    def _pre_parse_usage_dates(usage_dict):
        """Convert string date keys in a usage dict to datetime.date objects.

        Called once at init time so the hot-loop _get_usage_for_date can
        compare date objects directly instead of calling dateutil.parser.parse
        on every invocation.
        """
        if not usage_dict:
            return usage_dict
        parsed = {}
        for key, value in usage_dict.items():
            if key == "full_period":
                parsed[key] = value
            elif key == "by_hour":
                parsed[key] = OCPGenerator._parse_hour_ranges(value)
            else:
                parsed[parser.parse(key).date()] = value
        return parsed

    @staticmethod
    def _parse_hour_ranges(by_hour):
        """Normalize a by_hour mapping into (hours, value) pairs + default.

        Keys are hour ranges "9-17" (inclusive start, exclusive end,
        midnight-wrapping allowed, e.g. "22-6"), single hours "3", or
        "default" for unmatched hours (reading 0 when absent — explicit
        idle). The W8 sleep-signature fixture shape: business-hours
        active, outside idle.
        """
        if not isinstance(by_hour, dict):
            raise ValueError("by_hour must be a mapping of hour ranges to values")
        default = by_hour.get("default", 0)
        ranges = []
        for key, value in by_hour.items():
            if key == "default":
                continue
            part = str(key)
            if "-" in part:
                lo_str, hi_str = part.split("-", 1)
                lo, hi = int(lo_str), int(hi_str)
                if not (0 <= lo <= 24 and 0 <= hi <= 24):
                    raise ValueError(f"by_hour range {part!r} outside 0-24")
                if lo <= hi:
                    hours = frozenset(range(lo, hi))
                else:
                    hours = frozenset(range(lo, 24)) | frozenset(range(0, hi))
            else:
                hour = int(part)
                if not 0 <= hour <= 23:
                    raise ValueError(f"by_hour hour {part!r} outside 0-23")
                hours = frozenset({hour})
            ranges.append((hours, value))
        return ranges, default

    @staticmethod
    def _get_usage_for_date(usage_dict, start):
        """Return usage for specified hour.

        Resolution order: by_hour (hour-of-day shaping), full_period,
        then per-date keys.
        """
        if usage_dict:
            by_hour = usage_dict.get("by_hour")
            if by_hour is not None:
                ranges, default = by_hour
                for hours, value in ranges:
                    if start.hour in hours:
                        return value
                return default
            if "full_period" in usage_dict:
                return usage_dict["full_period"]
            return usage_dict.get(start.date())
        return None

    def _update_pod_data(self, row, start, end, **kwargs):
        """Update data with generator specific data."""
        user_pod_seconds = kwargs.get("pod_seconds")
        pod_seconds = user_pod_seconds or randint(2, HOUR)
        pod = kwargs.get("pod")
        cpu_limit = pod.pop("cpu_limit")
        mem_limit_gig = pod.pop("mem_limit_gig")

        cpu_request = min(pod.pop("cpu_request"), cpu_limit)
        mem_request_gig = min(pod.pop("mem_request_gig"), mem_limit_gig)
        cpu_usage = self._get_usage_for_date(kwargs.get("cpu_usage"), start)
        cpu = round(uniform(0.02, cpu_limit), 5)
        # ensure that cpu usage is not higher than cpu_limit
        if cpu_usage:
            cpu = min(cpu_limit, cpu_usage)

        mem_usage_gig = self._get_usage_for_date(kwargs.get("mem_usage_gig"), start)
        mem = round(uniform(1, mem_limit_gig), 2)
        # ensure that mem usage is not higher than mem_limit
        if mem_usage_gig:
            mem = min(mem_limit_gig, mem_usage_gig)

        pod["pod_usage_cpu_core_seconds"] = pod_seconds * cpu
        pod["pod_request_cpu_core_seconds"] = pod_seconds * cpu_request
        pod["pod_limit_cpu_core_seconds"] = pod_seconds * cpu_limit
        pod["pod_usage_memory_byte_seconds"] = pod_seconds * mem * GIGABYTE
        pod["pod_request_memory_byte_seconds"] = pod_seconds * mem_request_gig * GIGABYTE
        pod["pod_limit_memory_byte_seconds"] = pod_seconds * mem_limit_gig * GIGABYTE
        row.update(pod)
        return row

    def _update_vm_data(self, row, start, end, **kwargs):
        """Update data with generator specific data."""
        user_vm_seconds = kwargs.get("vm_seconds")
        vm_seconds = user_vm_seconds or randint(2, HOUR)
        vm = kwargs.get("vm")
        cpu_limit = vm.get("vm_cpu_limit_cores")
        mem_limit_bytes = vm.get("vm_memory_limit_bytes")

        cpu_request_cores = min(vm.get("vm_cpu_request_cores"), cpu_limit)
        cpu_request_sockets = min(vm.get("vm_cpu_request_sockets"), cpu_limit)
        cpu_request_threads = min(vm.get("vm_cpu_request_threads"), cpu_limit)
        mem_request_bytes = min(vm.get("vm_memory_request_bytes"), mem_limit_bytes)
        cpu_usage = self._get_usage_for_date(kwargs.get("cpu_usage"), start)
        cpu = round(uniform(0.02, cpu_limit), 5)
        # ensure that cpu usage is not higher than cpu_limit
        if cpu_usage:
            cpu = min(cpu_limit, cpu_usage)

        mem_usage_gig = self._get_usage_for_date(kwargs.get("mem_usage_gig"), start)
        mem = round(uniform(1024, mem_limit_bytes), 2)
        # ensure that mem usage is not higher than mem_limit
        if mem_usage_gig:
            mem = min(mem_limit_bytes, mem_usage_gig)

        vm["vm_cpu_usage_total_seconds"] = vm_seconds * cpu
        vm["vm_cpu_request_core_seconds"] = vm_seconds * cpu_request_cores
        vm["vm_cpu_request_socket_seconds"] = vm_seconds * cpu_request_sockets
        vm["vm_cpu_request_thread_seconds"] = vm_seconds * cpu_request_threads

        vm["vm_cpu_limit_core_seconds"] = vm_seconds * cpu_limit

        vm["vm_memory_usage_byte_seconds"] = vm_seconds * mem
        vm["vm_memory_request_byte_seconds"] = vm_seconds * mem_request_bytes
        vm["vm_memory_limit_byte_seconds"] = vm_seconds * mem_limit_bytes

        vm["vm_uptime_total_seconds"] = vm_seconds

        if vc_capacity := kwargs.get("vc_capacity"):
            vm["vm_disk_allocated_size_byte_seconds"] = vc_capacity * HOUR

        row.update(vm)
        return row

    def _randomize_ros_ocp_line_values(self, pod_in):
        """Randomize usage values for each line item or ROS report"""
        values_to_randomize = [
            "cpu_usage_container_avg",
            "cpu_usage_container_min",
            "cpu_usage_container_max",
            "cpu_usage_container_sum",
            "cpu_throttle_container_avg",
            "cpu_throttle_container_max",
            "cpu_throttle_container_min",
            "cpu_throttle_container_sum",
            "memory_usage_container_avg",
            "memory_usage_container_min",
            "memory_usage_container_max",
            "memory_usage_container_sum",
            "memory_rss_usage_container_avg",
            "memory_rss_usage_container_min",
            "memory_rss_usage_container_max",
            "memory_rss_usage_container_sum",
        ]
        randomization_value = uniform(0.9, 1.1)
        cpu_limit = pod_in.get("cpu_limit_container_avg", 1000000)
        memory_limit = pod_in.get("memory_limit_container_avg", 1e20)

        gpu_values_to_randomize = [
            "accelerator_frame_buffer_usage_min",
            "accelerator_frame_buffer_usage_max",
            "accelerator_frame_buffer_usage_avg",
            "tensor_pipe_active_min",
            "tensor_pipe_active_max",
            "tensor_pipe_active_avg",
            "dram_active_min",
            "dram_active_max",
            "dram_active_avg",
            "sm_active_min",
            "sm_active_max",
            "sm_active_avg",
        ]

        pod_out = pod_in.copy()
        for pod_key in values_to_randomize:
            if pod_value := pod_in.get(pod_key):
                if pod_key.startswith("cpu"):
                    pod_out[pod_key] = round(min(randomization_value * pod_value, cpu_limit), 5)
                else:
                    pod_out[pod_key] = round(min(randomization_value * pod_value, memory_limit))
        for pod_key in gpu_values_to_randomize:
            pod_value = pod_in.get(pod_key)
            if pod_value and pod_value != "":
                if pod_key.startswith("accelerator_frame"):
                    pod_out[pod_key] = round(randomization_value * pod_value, 1)
                else:
                    pod_out[pod_key] = round(min(1.0, max(0.0, randomization_value * pod_value)), 4)
        return pod_out

    @staticmethod
    def _clamp_usage_dict(usage_dict, limit):
        """Clamp usage values to the limit, recursing into by_hour."""
        clamped = {}
        for key, value in usage_dict.items():
            if isinstance(value, dict):
                clamped[key] = OCPGenerator._clamp_usage_dict(value, limit)
            else:
                clamped[key] = min(value, limit)
        return clamped

    def _update_ros_ocp_pod_data(self, row, start, end, **kwargs):
        """Update data with generator specific data."""
        pod = kwargs.get("pod")
        if pod and not self.constant_values_ros_ocp:
            pod = self._randomize_ros_ocp_line_values(pod)
        row.update(pod)
        # by_hour shaping (#727): resolve the hour's value at row time,
        # overriding the per-pod constant placeholder (and the per-row
        # randomization) with a deterministic figure. The W8 sleep
        # signature needs business-hours-active / outside-idle workloads,
        # which full_period cannot express.
        cpu_usage = kwargs.get("cpu_usage")
        if cpu_usage and "by_hour" in cpu_usage:
            value = self._get_usage_for_date(cpu_usage, start)
            if value is not None:
                limit = pod.get("cpu_limit_container_avg") if pod else None
                if limit:
                    value = min(value, limit)
                value = round(value, 5)
                row["cpu_usage_container_avg"] = value
                row["cpu_usage_container_min"] = value
                row["cpu_usage_container_max"] = value
                row["cpu_usage_container_sum"] = value
        return row

    def _update_storage_data(self, row, start, end, **kwargs):
        """Update data with generator specific data."""
        volume_claim_usage_gig = self._get_usage_for_date(kwargs.get("volume_claim_usage_gig"), start)

        volume_request = kwargs.get("volume_request", 0)
        # volume_request_storage_byte_seconds is empty for claimless PersistentVolumes
        volume_request_storage_byte_seconds = volume_request * HOUR if volume_request > 0 else None
        vc_capacity_gig = kwargs["vc_capacity"] / GIGABYTE

        vc_usage_gig = round(uniform(2.0, vc_capacity_gig), 2)
        if volume_claim_usage_gig is not None:
            vc_usage_gig = min(volume_claim_usage_gig, vc_capacity_gig)
        # persistentvolumeclaim_usage_byte_seconds is empty for claimless PersistentVolumes
        vc_usage = vc_usage_gig * GIGABYTE * HOUR if volume_request_storage_byte_seconds else None

        vm_name = kwargs.get("vm_name") or ""
        if not vm_name:
            vm_name = vm_name_from_virt_launcher_pod(kwargs.get("pod") or "")

        data = {
            "namespace": kwargs.get("namespace"),
            "pod": kwargs.get("pod"),
            "vm_name": vm_name,
            "node": kwargs.get("node"),
            "persistentvolumeclaim": kwargs.get("volume_claim"),
            "persistentvolume": kwargs.get("volume_name"),
            "storageclass": kwargs.get("storage_class"),
            "csi_driver": kwargs.get("csi_driver"),
            "csi_volume_handle": kwargs.get("csi_volume_handle"),
            "persistentvolumeclaim_capacity_bytes": vc_capacity_gig * GIGABYTE,
            "persistentvolumeclaim_capacity_byte_seconds": vc_capacity_gig * GIGABYTE * HOUR,
            "volume_request_storage_byte_seconds": volume_request_storage_byte_seconds,
            "persistentvolumeclaim_usage_byte_seconds": vc_usage,
            "persistentvolume_labels": kwargs.get("volume_labels"),
            "persistentvolumeclaim_labels": kwargs.get("volume_claim_labels"),
        }
        row.update(data)
        return row

    def _update_node_label_data(self, row, start, end, **kwargs):
        """Update data with generator specific data."""
        data = {"node": kwargs.get("node"), "node_labels": kwargs.get("node_labels")}
        row.update(data)
        return row

    def _update_namespace_label_data(self, row, start, end, **kwargs):
        """Update data with generator specific data."""
        data = {"namespace": kwargs.get("namespace"), "namespace_labels": kwargs.get("namespace_labels")}
        row.update(data)
        return row

    def _update_data(self, row, start, end, **kwargs):
        """Update data with generator specific data."""
        row = self._add_common_usage_info(row, start, end)
        if kwargs.get(REPORT_TYPE):
            report_type = kwargs.get(REPORT_TYPE)
            method = self.ocp_report_generation.get(report_type).get("_update_data")
            row = method(row, start, end, **kwargs)
        return row

    def _gen_hourly_pods_usage(self, **kwargs):
        """Create hourly data for pod usage."""
        for hour in self.hours:
            start = hour.get("start")
            end = hour.get("end")

            if self._nodes:
                for pod_name, _ in self.pods.items():
                    cpu_usage = self.pods[pod_name].get("cpu_usage", None)
                    mem_usage_gig = self.pods[pod_name].get("mem_usage_gig", None)
                    pod_seconds = self.pods[pod_name].get("pod_seconds", None)
                    pod = self.pods[pod_name].copy()
                    row = self._init_data_row(start, end, **kwargs)
                    row = self._update_data(
                        row,
                        start,
                        end,
                        pod=pod,
                        cpu_usage=cpu_usage,
                        mem_usage_gig=mem_usage_gig,
                        pod_seconds=pod_seconds,
                        **kwargs,
                    )
                    row.pop("cpu_usage", None)
                    row.pop("mem_usage_gig", None)
                    row.pop("pod_seconds", None)
                    yield row
            else:
                pod_count = len(self.pods)
                num_pods = randint(2, pod_count)
                pod_index_list = range(pod_count)
                pod_choices = list(set(choices(pod_index_list, k=num_pods)))
                pod_keys = list(self.pods.keys())
                for pod_choice in pod_choices:
                    pod_name = pod_keys[pod_choice]
                    pod = self.pods[pod_name].copy()
                    row = self._init_data_row(start, end, **kwargs)
                    yield self._update_data(row, start, end, pod=pod, **kwargs)

    def _gen_hourly_vm_usage(self, **kwargs):
        """Create hourly data for vm usage."""
        for hour in self.hours:
            start = hour.get("start")
            end = hour.get("end")

            if self._nodes:
                for vm_name, _ in self.vms.items():
                    cpu_usage = self.vms[vm_name].get("cpu_usage", None)
                    mem_usage_gig = self.vms[vm_name].get("mem_usage_gig", None)
                    vm_seconds = self.vms[vm_name].get("vm_seconds", None)
                    vc_capacity = self.vms[vm_name].get("vc_capacity", None)
                    vm = self.vms[vm_name].copy()
                    row = self._init_data_row(start, end, **kwargs)
                    row = self._update_data(
                        row,
                        start,
                        end,
                        vm=vm,
                        cpu_usage=cpu_usage,
                        mem_usage_gig=mem_usage_gig,
                        vm_seconds=vm_seconds,
                        vc_capacity=vc_capacity,
                        **kwargs,
                    )
                    row.pop("cpu_usage", None)
                    row.pop("mem_usage_gig", None)
                    row.pop("vm_seconds", None)
                    row.pop("vc_capacity", None)
                    yield row
            else:
                vm_count = len(self.vms)
                num_vms = randint(2, vm_count)
                vm_index_list = range(vm_count)
                vm_choices = list(set(choices(vm_index_list, k=num_vms)))
                vm_keys = list(self.vms.keys())
                for vm_choice in vm_choices:
                    vm_name = vm_keys[vm_choice]
                    vm = self.vms[vm_name].copy()
                    vc_capacity = vm.get("vc_capacity", None)
                    row = self._init_data_row(start, end, **kwargs)
                    row = self._update_data(row, start, end, vm=vm, vc_capacity=vc_capacity, **kwargs)
                    row.pop("vc_capacity", None)
                    yield row

    def _gen_quarter_hourly_ros_ocp_pods_usage(self, **kwargs):
        """Create ROS container rows. GPU pods yield one row per distinct gpu_uuid."""
        # Arm the namespace accumulator: from here on the namespace file is the
        # per-interval aggregate of what this pass emits (#773).
        self._ns_interval_sums = {}
        for quarter_hour in self.quarter_hours:
            start = quarter_hour.get("start")
            end = quarter_hour.get("end")
            if self._nodes:
                pod_names = list(self.pods)
            else:
                pod_count = len(self.pods)
                num_pods = randint(2, pod_count)
                pod_index_list = range(pod_count)
                pod_choices = list(set(choices(pod_index_list, k=num_pods)))
                pod_keys = list(self.pods.keys())
                pod_names = [pod_keys[i] for i in pod_choices]
            for pod_name in pod_names:
                for variant_index, pod in enumerate(self._ros_pod_gpu_variants(pod_name)):
                    row = self._init_data_row(start, end, **kwargs)
                    # cpu_usage rides along for by_hour shaping at row time
                    # (#727) — the cost-path precedent (line ~2192).
                    row = self._update_data(
                        row, start, end, pod=pod, cpu_usage=self.pods[pod_name].get("cpu_usage"), **kwargs
                    )
                    # One accumulation per pod: GPU variants duplicate the whole
                    # pod (same CPU/memory, different gpu_uuid), so summing every
                    # emitted row would multiply usage by the GPU count.
                    if variant_index == 0:
                        self._accumulate_namespace_sums(row, start)
                    yield row

    def _accumulate_namespace_sums(self, row, start):
        """Add one emitted container row to its (interval, namespace) sums (#773)."""
        namespace = row.get("namespace")
        if not namespace:
            return
        by_namespace = self._ns_interval_sums.setdefault(start, {})
        sums = by_namespace.get(namespace)
        if sums is None:
            sums = by_namespace[namespace] = [0] * self._NAMESPACE_SUM_SLOTS
        for index, value in enumerate(self._NAMESPACE_SUM_GETTER(row)):
            sums[index] += value
        sums[self._NAMESPACE_SUM_POD_INDEX] += 1

    def _namespace_data_from_sums(self, namespace, sums):
        """Build one namespace row from per-interval container sums.

        Usage avg/min/max are sums over the interval's emitted container rows,
        so the namespace row equals what the pods pass wrote for that interval.
        The maxima are therefore the sum of the pod maxima — an upper bound on
        the true within-interval namespace maximum (pods rarely peak together),
        and the minima the matching lower bound; they are documented bounds, not
        sampled peaks. Consumers use ``*_max`` for digest/boxplot diagnostics,
        never for quota sizing, so erring high is the safe direction (ADR-0356).
        """
        values = dict(zip(self._NAMESPACE_SUM_TARGET_COLUMNS, sums))
        cpu_request_sum = values["cpu_request_namespace_sum"]
        cpu_limit_sum = values["cpu_limit_namespace_sum"]
        memory_request_sum = values["memory_request_namespace_sum"]
        memory_limit_sum = values["memory_limit_namespace_sum"]

        quota_cfg = self.namespace_resource_quota.get(namespace, {})
        quota_used = namespace_quota_used_values(
            quota_cfg,
            cpu_request_sum,
            cpu_limit_sum,
            memory_request_sum,
            memory_limit_sum,
            constant_values_ros_ocp=self.constant_values_ros_ocp,
        )
        quota_extended = (
            namespace_quota_extended_values(quota_cfg, constant_values_ros_ocp=self.constant_values_ros_ocp)
            if quota_cfg
            else {"quota_name": ""}
        )

        total_pods = sums[self._NAMESPACE_SUM_POD_INDEX]
        return {
            "namespace": namespace,
            **quota_extended,
            "cpu_request_namespace_sum": cpu_request_sum,
            "cpu_limit_namespace_sum": cpu_limit_sum,
            **quota_used,
            "cpu_usage_namespace_avg": round(values["cpu_usage_namespace_avg"], 5),
            "cpu_usage_namespace_max": round(values["cpu_usage_namespace_max"], 5),
            "cpu_usage_namespace_min": round(values["cpu_usage_namespace_min"], 5),
            "cpu_throttle_namespace_avg": round(values["cpu_throttle_namespace_avg"], 5),
            "cpu_throttle_namespace_max": round(values["cpu_throttle_namespace_max"], 5),
            "cpu_throttle_namespace_min": round(values["cpu_throttle_namespace_min"], 5),
            "memory_request_namespace_sum": memory_request_sum,
            "memory_limit_namespace_sum": memory_limit_sum,
            "memory_usage_namespace_avg": round(float(values["memory_usage_namespace_avg"]), 5),
            "memory_usage_namespace_max": round(float(values["memory_usage_namespace_max"]), 5),
            "memory_usage_namespace_min": round(float(values["memory_usage_namespace_min"]), 5),
            "memory_rss_usage_namespace_avg": round(values["memory_rss_usage_namespace_avg"]),
            "memory_rss_usage_namespace_max": round(values["memory_rss_usage_namespace_max"]),
            "memory_rss_usage_namespace_min": round(values["memory_rss_usage_namespace_min"]),
            "namespace_running_pods_max": total_pods,
            "namespace_running_pods_avg": total_pods,
            "namespace_total_pods_max": total_pods,
            "namespace_total_pods_avg": total_pods,
        }

    @staticmethod
    def _pod_values_for_interval(pod_data, cpu_usage, start):
        """Resolve one pod's base values for an interval (no randomization).

        Only cpu usage has interval shaping (#727); memory stays at the pod
        template. Mirrors ``_update_ros_ocp_pod_data``'s by_hour override so the
        namespace-only fallback agrees with the container rows it would have
        produced.
        """
        if not cpu_usage or "by_hour" not in cpu_usage:
            return pod_data
        value = OCPGenerator._get_usage_for_date(cpu_usage, start)
        if value is None:
            return pod_data
        limit = pod_data.get("cpu_limit_container_avg")
        if limit:
            value = min(value, limit)
        value = round(value, 5)
        return {
            **pod_data,
            "cpu_usage_container_avg": value,
            "cpu_usage_container_min": value,
            "cpu_usage_container_max": value,
            "cpu_usage_container_sum": value,
        }

    def _aggregate_namespace_data(self, namespace, start, end):
        """Sum a namespace's base pod values for one interval.

        Fallback for a direct namespace-only generation, where no pods pass has
        armed the accumulator. Per-row randomization draws from the global
        random stream and cannot be replayed, so this resolves each pod's base
        value (with by_hour shaping) instead. Generation through the CLI always
        runs the pods pass first, which uses the accumulated emitted rows.
        """
        namespace_pods = [
            pod_name for pod_name, pod_data in self.ros_data.items() if pod_data.get("namespace") == namespace
        ]

        if not namespace_pods:
            return {}
        sums = [0] * self._NAMESPACE_SUM_SLOTS
        for pod_key in namespace_pods:
            cpu_usage = (self.pods.get(pod_key) or {}).get("cpu_usage")
            pod_data = self._pod_values_for_interval(self.ros_data[pod_key], cpu_usage, start)
            for index, (container_column, _) in enumerate(self._NAMESPACE_SUM_COLUMNS):
                sums[index] += pod_data.get(container_column, 0) or 0
        sums[self._NAMESPACE_SUM_POD_INDEX] = len(namespace_pods)
        return self._namespace_data_from_sums(namespace, sums)

    def _gen_quarter_hourly_ros_ocp_namespace_usage(self, **kwargs):
        """Create quarter-hourly namespace aggregated data from container data."""
        if self._ns_interval_sums is not None:
            for quarter_hour in self.quarter_hours:
                start = quarter_hour.get("start")
                end = quarter_hour.get("end")
                for namespace, sums in self._ns_interval_sums.get(start, {}).items():
                    yield self._namespace_row(
                        namespace, self._namespace_data_from_sums(namespace, sums), start, end, **kwargs
                    )

            return

        unique_namespaces = {
            pod_data.get("namespace") for pod_data in self.ros_data.values() if pod_data.get("namespace")
        }
        for quarter_hour in self.quarter_hours:
            start = quarter_hour.get("start")
            end = quarter_hour.get("end")

            for namespace in unique_namespaces:
                namespace_data = self._aggregate_namespace_data(namespace, start, end)
                if namespace_data and namespace_data.get("namespace"):
                    yield self._namespace_row(namespace, namespace_data, start, end, **kwargs)

    def _namespace_row(self, namespace, namespace_data, start, end, **kwargs):
        """Render one namespace aggregate as a full report row."""
        namespace_kwargs = {
            **kwargs,
            REPORT_TYPE: OCP_ROS_NAMESPACE_USAGE,
            "namespace": namespace,
            "namespace_data": namespace_data,
        }
        row = self._init_data_row(start, end, **namespace_kwargs)
        return self._update_data(row, start, end, **namespace_kwargs)

    def _update_ros_ocp_namespace_data(self, row, start, end, **kwargs):
        """Update the data row with aggregated namespace data."""
        aggregated_data = kwargs.get("namespace_data")
        if aggregated_data is None:
            namespace = kwargs.get("namespace", "")
            aggregated_data = self._aggregate_namespace_data(namespace, start, end)
        row.update(aggregated_data)
        return row

    def _gen_ros_cluster_quota_rows(self, **kwargs):
        """Create ClusterResourceQuota rows (one per CRQ per report period)."""
        if not self.cluster_resource_quotas:
            return
        start = self.start_date
        end = self.end_date
        for quota_config in self.cluster_resource_quotas:
            crq_kwargs = kwargs.copy()
            crq_kwargs[REPORT_TYPE] = OCP_ROS_CLUSTER_QUOTA
            row = self._init_data_row(start, end, **crq_kwargs)
            row = self._update_data(row, start, end, cluster_quota_config=quota_config, **crq_kwargs)
            row = self._add_common_usage_info(row, start, end, **crq_kwargs)
            yield row

    def _update_ros_cluster_quota_data(self, row, start, end, **kwargs):
        """Update the data row with ClusterResourceQuota hard/used values."""
        quota_config = kwargs.get("cluster_quota_config", {})
        row.update(
            cluster_quota_hard_and_used_values(
                quota_config,
                constant_values_ros_ocp=self.constant_values_ros_ocp,
            )
        )
        return row

    def _gen_hourly_storage_usage(self, **kwargs):
        """Create hourly data for storage usage."""
        for hour in self.hours:
            start = hour.get("start")
            end = hour.get("end")
            for volume_dict in self.volumes:
                for volume_name, volume in volume_dict.items():
                    node = volume.get("node")
                    namespace = volume.get("namespace", None)
                    storage_class = volume.get("storage_class", None)
                    csi_driver = volume.get("csi_driver", None)
                    csi_volume_handle = volume.get("csi_volume_handle", None)
                    volume_request = volume.get("volume_request", None)
                    vol_labels = volume.get("labels", None)
                    volume_claims = volume.get("volume_claims", [])
                    for vc_name, volume_claim in volume_claims.items():
                        pod = volume_claim.get("pod")
                        vm_name = volume_claim.get("vm_name") or ""
                        vc_labels = volume_claim.get("labels")
                        capacity = volume_claim.get("capacity")
                        volume_claim_usage_gig = volume_claim.get("volume_claim_usage_gig", None)
                        row = self._init_data_row(start, end, **kwargs)
                        yield self._update_data(
                            row,
                            start,
                            end,
                            volume_claim=vc_name,
                            pod=pod,
                            vm_name=vm_name,
                            node=node,
                            volume_claim_labels=vc_labels,
                            vc_capacity=capacity,
                            volume_claim_usage_gig=volume_claim_usage_gig,
                            storage_class=storage_class,
                            csi_driver=csi_driver,
                            csi_volume_handle=csi_volume_handle,
                            volume_name=volume_name,
                            volume_request=volume_request,
                            volume_labels=vol_labels,
                            namespace=namespace,
                            **kwargs,
                        )
                    if not volume_claims:
                        row = self._init_data_row(start, end, **kwargs)
                        yield self._update_data(
                            row,
                            start,
                            end,
                            storage_class=storage_class,
                            csi_driver=csi_driver,
                            csi_volume_handle=csi_volume_handle,
                            volume_name=volume_name,
                            vc_capacity=volume_request,
                            volume_labels=vol_labels,
                            **kwargs,
                        )

    def _gen_hourly_node_label_usage(self, **kwargs):
        """Create hourly data for nodel label report."""
        for hour in self.hours:
            start = hour.get("start")
            end = hour.get("end")
            for node in self.nodes:
                row = self._init_data_row(start, end, **kwargs)
                row = self._update_data(
                    row, start, end, node_labels=node.get("node_labels"), node=node.get("name"), **kwargs
                )
                yield row

    def _gen_hourly_namespace_label_usage(self, **kwargs):
        """Create hourly data for nodel label report."""
        for hour in self.hours:
            start = hour.get("start")
            end = hour.get("end")
            for node in self.nodes:
                if node.get("namespaces"):
                    for name, _ in node.get("namespaces").items():
                        row = self._init_data_row(start, end, **kwargs)
                        row = self._update_data(
                            row,
                            start,
                            end,
                            namespace_labels=node.get("namespaces").get(name).get("namespace_labels"),
                            namespace=name,
                            **kwargs,
                        )
                        yield row

    @staticmethod
    def _resolve_mig_partition_id(pod_name, mig_name, raw_mig_id):
        """Stable MIG partition id: generated from mig_name, or from YAML string/int."""
        if raw_mig_id is None:
            return f"MIG-{uuid5(NAMESPACE_DNS, mig_name)}"
        if isinstance(raw_mig_id, str):
            return raw_mig_id
        if isinstance(raw_mig_id, int):
            return f"MIG-{raw_mig_id}"
        try:
            return f"MIG-{int(raw_mig_id)}"
        except (ValueError, TypeError) as exc:
            raise ValueError(
                f"pod {pod_name}: mig_instance_id must be a string or integer, got {type(raw_mig_id).__name__}"
            ) from exc

    def _gen_gpus(self):  # noqa: C901
        """Create GPUs for pods and nodes that need them."""
        gpus = {}
        for pod_name, pod_data in self.pods.items():
            namespace = pod_data.get("namespace") or "random"
            bare_pod_name = pod_data.get("pod") or pod_name
            if not self._nodes:
                # Random generation: 10% of pods get GPUs - stable UUID per (node, namespace, pod, index)
                if randint(1, 10) == 1:
                    node_name = pod_data.get("node") or "random"
                    num_gpus = choice([1, 2, 4, 8])
                    pod_gpus = []
                    for gpu_idx in range(num_gpus):
                        gpu_model = choice(GPU_MODELS)
                        name = f"nise.ocp.gpu.{node_name}.{namespace}.{bare_pod_name}.{gpu_idx}"
                        gpu_uuid = f"GPU-{uuid5(NAMESPACE_DNS, name)}"
                        pod_gpus.append(
                            {
                                "gpu_uuid": gpu_uuid,
                                "gpu_model_name": gpu_model,
                                "gpu_vendor_name": GPU_VENDOR,
                                "gpu_memory_capacity_mib": _get_fb_total_mib(gpu_model),
                            }
                        )
                    gpus[pod_name] = pod_gpus
                continue

            node = next((n for n in self.nodes if n.get("name") == pod_data.get("node")), None)
            if not node or not node.get("namespaces"):
                continue

            ns_data = node.get("namespaces", {}).get(namespace, {})
            pod_spec = next((p for p in ns_data.get("pods", []) if p.get("pod_name") == bare_pod_name), None)
            if not pod_spec or not pod_spec.get("gpus"):
                continue

            node_name = node.get("name", "")
            pod_gpus = []
            for gpu_idx, gpu_spec in enumerate(pod_spec.get("gpus")):
                gpu_model = gpu_spec.get("gpu_model", choice(GPU_MODELS))
                name = f"nise.ocp.gpu.{node_name}.{namespace}.{bare_pod_name}.{gpu_idx}"
                parent_gpu_uuid = f"GPU-{uuid5(NAMESPACE_DNS, name)}"
                gpu_memory = gpu_spec.get("gpu_memory_capacity_mib", _get_fb_total_mib(gpu_model))
                mig_instances = gpu_spec.get("mig_instances", [])
                gpu_metric_overrides = {}
                for ovr_key in ("sm_active_avg", "tensor_pipe_active_avg", "dram_active_avg", "fb_usage_avg"):
                    if ovr_key in gpu_spec:
                        gpu_metric_overrides[ovr_key] = gpu_spec[ovr_key]

                if not mig_instances:
                    pod_gpus.append(
                        {
                            "gpu_uuid": parent_gpu_uuid,
                            "gpu_model_name": gpu_model,
                            "gpu_vendor_name": GPU_VENDOR,
                            "gpu_memory_capacity_mib": gpu_memory,
                            "mig_instance_id": None,
                            "mig_profile": None,
                            "mig_strategy": None,
                            "metric_overrides": gpu_metric_overrides,
                        }
                    )
                    continue

                for mig_idx, mig_spec in enumerate(mig_instances):
                    mig_profile = mig_spec.get("mig_profile")
                    mig_strategy = mig_spec.get("mig_strategy")
                    if not all([mig_profile, mig_strategy]):
                        raise ValueError(f"MIG instance for pod '{pod_name}' requires mig_profile and mig_strategy")
                    mig_name = f"nise.ocp.mig.{node_name}.{namespace}.{bare_pod_name}.{gpu_idx}.{mig_idx}"
                    mig_partition_id = self._resolve_mig_partition_id(
                        pod_name, mig_name, mig_spec.get("mig_instance_id")
                    )

                    pod_gpus.append(
                        {
                            "gpu_uuid": parent_gpu_uuid,
                            "gpu_model_name": gpu_model,
                            "gpu_vendor_name": GPU_VENDOR,
                            "gpu_memory_capacity_mib": gpu_memory,
                            "mig_instance_id": mig_partition_id,
                            "mig_profile": mig_profile,
                            "mig_strategy": mig_strategy,
                            "metric_overrides": gpu_metric_overrides,
                        }
                    )

            gpus[pod_name] = pod_gpus

        return gpus

    def _node_allocatable_gpu_counts(self):
        """Distinct GPU UUIDs per node. Nodes with no GPUs are omitted (count 0)."""
        uuids_by_node = defaultdict(set)
        for pod_name, pod_gpus in self.gpus.items():
            pod = self.pods.get(pod_name)
            if not pod:
                continue
            node_name = pod.get("node")
            if not node_name:
                continue
            for gpu in pod_gpus:
                uuid = gpu.get("gpu_uuid")
                if uuid:
                    uuids_by_node[node_name].add(uuid)
        return {node_name: len(uuids) for node_name, uuids in uuids_by_node.items()}

    def _distinct_gpus_by_uuid(self, pod_name):
        """First GPU dict per distinct gpu_uuid (MIG slices sharing a UUID collapse to one)."""
        seen = {}
        for gpu in self.gpus.get(pod_name) or []:
            uuid = gpu.get("gpu_uuid")
            if not uuid or uuid in seen:
                continue
            seen[uuid] = gpu
        return list(seen.values())

    def _overlay_ros_gpu(self, pod, gpu):
        """Stamp DCGM columns and gpu_uuid from one physical GPU onto a ROS pod dict."""
        gpu_model = gpu["gpu_model_name"]
        gpu_memory = gpu.get("gpu_memory_capacity_mib", _get_fb_total_mib(gpu_model))
        pod.update(_gen_ros_gpu_metrics(gpu_model, gpu_memory, gpu.get("mig_profile"), gpu.get("metric_overrides")))
        pod["gpu_uuid"] = gpu.get("gpu_uuid") or ""

    def _ros_pod_gpu_variants(self, pod_name):
        """Yield ROS pod copies, one per distinct GPU UUID (or a single copy if none)."""
        template = self.ros_data[pod_name]
        gpus = self._distinct_gpus_by_uuid(pod_name)
        if not gpus:
            yield template.copy()
            return
        for gpu in gpus:
            pod = template.copy()
            self._overlay_ros_gpu(pod, gpu)
            yield pod

    def _enrich_ros_data_with_gpus(self):
        """Add GPU profiling metrics to the per-pod ROS template.

        ros_data stays one entry per pod (namespace ROS sums that map).
        CSV emit clones one full row per distinct gpu_uuid. The template
        keeps the first UUID's DCGM. Pods without GPUs get empty GPU
        columns. node_allocatable_gpu_count is the distinct GPU UUID
        count on that node (0 if none).
        """
        gpu_counts = self._node_allocatable_gpu_counts()
        for pod_name, ros_pod in self.ros_data.items():
            ros_pod["node_allocatable_gpu_count"] = gpu_counts.get(ros_pod.get("node"), 0)
            gpus = self._distinct_gpus_by_uuid(pod_name)
            if gpus:
                self._overlay_ros_gpu(ros_pod, gpus[0])
            else:
                ros_pod.update(_EMPTY_GPU_METRICS)

    def _assert_pod_identity_maps_consistent(self):
        """Pod- and VM-derived maps must agree with the names recorded per namespace.

        A divergence means one map was keyed by a bare pod name again (#775,
        #821) or a random draw reused an identity and the later write silently
        replaced the earlier one (#860). Comparing map key sets alone cannot
        see the second case: both sides collapse the duplicate.
        """
        if set(self.ros_data) != set(self.pods):
            missing = sorted(set(self.pods) - set(self.ros_data))
            extra = sorted(set(self.ros_data) - set(self.pods))
            raise ValueError(f"pods/ros_data identity mismatch: missing from ros_data {missing}, unexpected {extra}")
        if not set(self.gpus) <= set(self.pods):
            raise ValueError(f"gpus reference unknown pod identities: {sorted(set(self.gpus) - set(self.pods))}")
        self._assert_names_match_identities("pod", self.namespace2pods, self.pods)
        self._assert_names_match_identities("vm", self.namespace2vm, self.vms)

    @staticmethod
    def _assert_names_match_identities(kind, names_by_namespace, identities):
        """Each name recorded per namespace must own exactly one identity entry."""
        declared = {}
        for namespace, names in names_by_namespace.items():
            for name in names:
                key = pod_key(namespace, name)
                declared[key] = declared.get(key, 0) + 1
        duplicated = sorted(key for key, count in declared.items() if count > 1)
        if duplicated:
            raise ValueError(f"duplicate {kind} identities in the namespace lists: {duplicated}")
        if set(declared) != set(identities):
            missing = sorted(set(declared) - set(identities))
            unexpected = sorted(set(identities) - set(declared))
            raise ValueError(
                f"{kind} identity mismatch: listed but not stored {missing}, stored but not listed {unexpected}"
            )

    def _gen_hourly_gpu_usage(self, **kwargs):
        """Create hourly data for GPU usage."""
        for hour in self.hours:
            start = hour.get("start")
            end = hour.get("end")

            for pod_name, pod_gpus in self.gpus.items():
                pod_data = self.pods.get(pod_name)
                if not pod_data:
                    continue

                node = pod_data.get("node")
                namespace = pod_data.get("namespace")
                pod_seconds = pod_data.get("pod_seconds")

                # gpu_pod_uptime matches pod uptime (all GPUs in a pod have same uptime)
                gpu_pod_uptime = pod_seconds if pod_seconds else randint(2, HOUR)

                for gpu in pod_gpus:
                    row = self._init_data_row(start, end, **kwargs)

                    row = self._update_data(
                        row,
                        start,
                        end,
                        node=node,
                        namespace=namespace,
                        pod=pod_data.get("pod"),
                        gpu_uuid=gpu["gpu_uuid"],
                        gpu_model_name=gpu["gpu_model_name"],
                        gpu_vendor_name=gpu["gpu_vendor_name"],
                        gpu_memory_capacity_mib=gpu["gpu_memory_capacity_mib"],
                        gpu_pod_uptime=gpu_pod_uptime,
                        mig_instance_id=gpu.get("mig_instance_id"),
                        mig_profile=gpu.get("mig_profile"),
                        mig_strategy=gpu.get("mig_strategy"),
                        **kwargs,
                    )
                    yield row

    def _update_gpu_data(self, row, start, end, **kwargs):
        """Update data with GPU specific data."""
        data = {
            "node": kwargs.get("node"),
            "namespace": kwargs.get("namespace"),
            "pod": kwargs.get("pod"),
            "gpu_uuid": kwargs.get("gpu_uuid"),
            "gpu_model_name": kwargs.get("gpu_model_name"),
            "gpu_vendor_name": kwargs.get("gpu_vendor_name"),
            "gpu_memory_capacity_mib": kwargs.get("gpu_memory_capacity_mib"),
            "gpu_pod_uptime": kwargs.get("gpu_pod_uptime"),
            "mig_instance_id": kwargs.get("mig_instance_id"),
            "mig_profile": kwargs.get("mig_profile"),
            "mig_strategy": kwargs.get("mig_strategy"),
        }
        row.update(data)
        return row

    def _gen_snapshots(self):
        """Generate fake VolumeSnapshot inventory data for testing snapshot staleness detection.

        If `self._attributes` contains a "snapshots" key, uses that list of dicts
        for deterministic test data (static YAML support). Otherwise, generates
        random snapshot data from volumes.
        """
        if self._attributes and "snapshots" in self._attributes:
            return self._gen_snapshots_from_static(self._attributes["snapshots"])

        snapshots = []
        now = self.start_date
        managed_tools = ["velero", "kasten-k10", "trident-protect"]
        snapshot_classes = ["csi-hostpath-snapclass", "ocs-storagecluster-rbdplugin-snapclass", "ebs-snapclass"]

        for volume_dict in self.volumes:
            for _volume_name, volume in volume_dict.items():
                namespace = volume.get("namespace", "default")
                volume_claims = volume.get("volume_claims", {})
                storageclass = volume.get("storage_class", "gp3-csi")

                for vc_name in volume_claims:
                    num_snaps = randint(1, 4)
                    for i in range(num_snaps):
                        age_days = randint(1, 180)
                        creation = now - datetime.timedelta(days=age_days)
                        snap_name = f"{vc_name}-snap-{creation.strftime('%Y%m%d')}-{i}"

                        is_managed = randint(1, 10) <= 2
                        is_orphaned = randint(1, 10) <= 2
                        is_restored = randint(1, 10) <= 3

                        labels = {}
                        if is_managed:
                            tool = managed_tools[randint(0, len(managed_tools) - 1)]
                            if tool == "velero":
                                labels["velero.io/backup-name"] = f"daily-{creation.strftime('%Y%m%d')}"
                            elif tool == "kasten-k10":
                                labels["k10.kasten.io/appName"] = "db-backup"
                            else:
                                labels["protect.trident.netapp.io/policy"] = "daily"

                        snapshots.append(
                            {
                                "namespace": namespace,
                                "snapshot_name": snap_name,
                                "source_pvc_name": "" if is_orphaned else vc_name,
                                "volume_snapshot_class": snapshot_classes[randint(0, len(snapshot_classes) - 1)],
                                "storageclass": storageclass,
                                "creation_timestamp": creation.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                "restore_size_bytes": randint(1, 100) * GIGABYTE,
                                "ready_to_use": "true",
                                "source_pvc_exists": "false" if is_orphaned else "true",
                                "restored_pvc_count": randint(1, 3) if is_restored else 0,
                                "labels": labels,
                            }
                        )

        # Add a few explicitly stale/never-restored snapshots for test coverage
        if snapshots:
            ns = snapshots[0]["namespace"]
            old_date = (now - datetime.timedelta(days=120)).strftime("%Y-%m-%dT%H:%M:%SZ")
            snapshots.append(
                {
                    "namespace": ns,
                    "snapshot_name": "legacy-backup-never-restored",
                    "source_pvc_name": "data-pvc-legacy",
                    "volume_snapshot_class": snapshot_classes[0],
                    "storageclass": "gp3-csi",
                    "creation_timestamp": old_date,
                    "restore_size_bytes": 50 * GIGABYTE,
                    "ready_to_use": "true",
                    "source_pvc_exists": "true",
                    "restored_pvc_count": 0,
                    "labels": {},
                }
            )

        return snapshots

    def _gen_snapshots_from_static(self, static_snapshots):
        """Generate snapshot inventory from static YAML data for deterministic test output.

        Each entry in static_snapshots should be a dict with keys matching
        the snapshot schema. Missing keys get defaults:
          - snapshot_name: required
          - namespace: defaults to "default"
          - source_pvc_name: defaults to ""
          - volume_snapshot_class: defaults to "csi-hostpath-snapclass"
          - storageclass: defaults to "gp3-csi"
          - creation_days_ago: int, converted to creation_timestamp (default: 30)
          - creation_timestamp: explicit ISO timestamp (overrides creation_days_ago)
          - restore_size_bytes: int (default: 10 * GIGABYTE)
          - ready_to_use: "true"/"false" (default: "true")
          - source_pvc_exists: "true"/"false" (default: "true")
          - restored_pvc_count: int (default: 0)
          - labels: dict (default: {})
        """
        snapshots = []
        now = self.start_date
        for entry in static_snapshots:
            creation_ts = entry.get("creation_timestamp")
            if not creation_ts:
                days_ago = entry.get("creation_days_ago", 30)
                creation_ts = (now - datetime.timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")

            snapshots.append(
                {
                    "namespace": entry.get("namespace", "default"),
                    "snapshot_name": entry["snapshot_name"],
                    "source_pvc_name": entry.get("source_pvc_name", ""),
                    "volume_snapshot_class": entry.get("volume_snapshot_class", "csi-hostpath-snapclass"),
                    "storageclass": entry.get("storageclass", "gp3-csi"),
                    "creation_timestamp": creation_ts,
                    "restore_size_bytes": entry.get("restore_size_bytes", 10 * GIGABYTE),
                    "ready_to_use": str(entry.get("ready_to_use", "true")).lower(),
                    "source_pvc_exists": str(entry.get("source_pvc_exists", "true")).lower(),
                    "restored_pvc_count": entry.get("restored_pvc_count", 0),
                    "labels": entry.get("labels", {}),
                }
            )
        return snapshots

    def _gen_snapshot_inventory_rows(self, **kwargs):
        """Generate snapshot inventory rows (one per snapshot per interval)."""
        for hour in self.hours:
            start = hour.get("start")
            end = hour.get("end")
            for snap in self.snapshots:
                row = self._init_data_row(start, end, **kwargs)
                row = self._update_data(row, start, end, snapshot=snap, **kwargs)
                yield row
            break  # Snapshot inventory is point-in-time, emit once per generation

    def _update_snapshot_data(self, row, start, end, **kwargs):
        """Fill snapshot inventory row with snapshot data."""
        snap = kwargs.get("snapshot", {})
        data = {
            "namespace": snap.get("namespace", ""),
            "snapshot_name": snap.get("snapshot_name", ""),
            "source_pvc_name": snap.get("source_pvc_name", ""),
            "volume_snapshot_class": snap.get("volume_snapshot_class", ""),
            "storageclass": snap.get("storageclass", ""),
            "creation_timestamp": snap.get("creation_timestamp", ""),
            "restore_size_bytes": snap.get("restore_size_bytes", 0),
            "ready_to_use": snap.get("ready_to_use", "true"),
            "source_pvc_exists": snap.get("source_pvc_exists", "true"),
            "restored_pvc_count": snap.get("restored_pvc_count", 0),
            "labels": json.dumps(snap.get("labels", {})),
        }
        row.update(data)
        return row

    def _register_attribute_gated_reports(self, nodepool_report, slo_report, apitax_report, hcp_capacity_report):
        """Apply the attribute gates for the KMO-contract report types.

        Each report type (nodepool, slo, apitax, hcp-capacity) emits only
        when its static-YAML block is present — the capacity pattern.
        """
        if self.hcp_nodepool is not None:
            self.ocp_report_generation.update(nodepool_report)
        if self.hcp_slo is not None:
            self.ocp_report_generation.update(slo_report)
        if self.hcp_apitax is not None:
            self.ocp_report_generation.update(apitax_report)
        if self.hcp_capacity is not None:
            self.ocp_report_generation.update(hcp_capacity_report)

    def _gen_hcp_capacity_rows(self, **kwargs):
        """Generate HCP fleet-capacity rows (one observation per hour).

        The monthly file accumulates hourly observations, mirroring the
        operator: observed_at is the hour end (start + 59m59s), which is
        the KMO convention.
        """
        for hour in self.hours:
            start = hour.get("start")
            end = hour.get("end")
            row = self._init_data_row(start, end, **kwargs)
            row = self._update_data(row, start, end, **kwargs)
            yield row

    def _update_hcp_capacity_data(self, row, start, end, **kwargs):
        """Fill a fleet-capacity row from the hcp_capacity attribute knobs.

        Deterministic by design: QPS moves hourly via fixed arithmetic
        around the base (never faker) so emitted bytes are stable and the
        consumer's mce_may_be_stale detection sees a moving native
        observation against frozen MCE references.
        """
        cfg = dict(HCP_CAPACITY_DEFAULTS)
        if self.hcp_capacity:
            cfg.update(self.hcp_capacity)

        qps_known = bool(cfg.get("ready_hcp_qps_known"))
        qps = ""
        if qps_known:
            base = float(cfg.get("base_ready_hcp_qps"))
            # Fixed +/-50 swing in 25-step increments keyed on the hour of
            # day: consecutive hours differ, the series repeats per day.
            qps = base + 25 * ((start.hour % 5) - 2)

        observed_at = end.strftime("%Y-%m-%dT%H:%M:%SZ")
        mce_sampled_at = cfg.get("mce_sampled_at") or observed_at

        data = {
            "observed_at": observed_at,
            "mce_sampled_at": mce_sampled_at,
            "operator_version": cfg.get("operator_version"),
            "ocp_version": cfg.get("ocp_version"),
            "mce_version": cfg.get("mce_version", ""),
            # Contract-fixed: the backend parser rejects any other value.
            "native_model_version": "hcp-published-sizing-v1",
            "collection_interval_minutes": cfg.get("collection_interval_minutes"),
            "upload_cycle_minutes": cfg.get("upload_cycle_minutes"),
            "inventory_complete": str(bool(cfg.get("inventory_complete"))).lower(),
            "current_hc_count": cfg.get("current_hc_count"),
            "ready_hcp_count": cfg.get("ready_hcp_count"),
            "average_ready_hcp_qps": qps,
            "ready_hcp_qps_known": str(qps_known).lower(),
            "hosted_availability_basis": cfg.get("hosted_availability_basis"),
            "eligible_worker_cpu_allocatable_millicores": cfg.get("eligible_worker_cpu_allocatable_millicores"),
            "eligible_worker_memory_allocatable_bytes": cfg.get("eligible_worker_memory_allocatable_bytes"),
            "eligible_worker_max_pods": cfg.get("eligible_worker_max_pods"),
            "worker_placement_known": str(bool(cfg.get("worker_placement_known"))).lower(),
            "pressure_state": cfg.get("pressure_state"),
            "mce_request_max_hcs": cfg.get("mce_request_max_hcs"),
            "mce_low_qps_max_hcs": cfg.get("mce_low_qps_max_hcs"),
            "mce_average_qps_max_hcs": cfg.get("mce_average_qps_max_hcs"),
            "mce_medium_qps_max_hcs": cfg.get("mce_medium_qps_max_hcs"),
            "mce_high_qps_max_hcs": cfg.get("mce_high_qps_max_hcs"),
            "shared_infrastructure": str(bool(cfg.get("shared_infrastructure"))).lower(),
        }
        row.update(data)
        return row

    def _gen_hcp_nodepool_rows(self, **kwargs):
        """Generate NodePool rollup rows (one observation per hour per pool).

        The monthly file accumulates hourly observations, mirroring the
        operator: window_end is start + 59m59s (the KMO convention) and
        collected_at rides the window end.
        """
        for hour in self.hours:
            start = hour.get("start")
            end = hour.get("end")
            for pool in self.hcp_nodepool.get("pools", []):
                row = self._init_data_row(start, end, **kwargs)
                row = self._update_data(row, start, end, nodepool_pool=pool, **kwargs)
                yield row

    def _update_hcp_nodepool_data(self, row, start, end, **kwargs):
        """Fill a NodePool row from the pool's knobs (deterministic, no faker).

        Day overrides (0-based offsets from the generation start) model
        the parked/mid-transition fixture shapes: spec=0 AND status=0
        sustained is the #674 short-lane parked reading; a day with live
        replicas is the mid-transition veto case.
        """
        pool = kwargs.get("nodepool_pool") or {}
        spec = pool.get("spec_replicas", 0)
        status = pool.get("status_replicas", spec)
        for override in pool.get("day_overrides", []):
            if override.get("day") == (start - self.start_date).days:
                spec = override.get("spec_replicas", spec)
                status = override.get("status_replicas", spec)
        data = {
            "hc_cluster_id": pool.get("hc_cluster_id"),
            "pool_name": pool.get("pool_name"),
            "window_start": start,
            "window_end": end,
            "spec_replicas": spec,
            "status_replicas": status,
            "autoscaling": pool.get("autoscaling", ""),
            "collected_at": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": self.hcp_nodepool.get("source", "hypershift"),
        }
        row.update(data)
        return row

    def _gen_hcp_slo_rows(self, **kwargs):
        """Generate SLO bucket rows: one cumulative snapshot per hour per le.

        The +Inf row always rides along (the parser's contract). Fixed
        arithmetic only — emitted bytes are stable.
        """
        for hour in self.hours:
            start = hour.get("start")
            end = hour.get("end")
            for entry in self.hcp_slo.get("verb_groups", []):
                for le in self._histogram_les(entry):
                    row = self._init_data_row(start, end, **kwargs)
                    row = self._update_data(row, start, end, slo_entry=entry, le=le, **kwargs)
                    yield row

    def _update_hcp_slo_data(self, row, start, end, **kwargs):
        """Fill one SLO bucket row (cumulative histogram semantics).

        Calm hours grow every le equally (all observations land below the
        smallest bound); the final hot_final_hours concentrate hot_count
        at hot_le and above. The hot tail lands in the FINAL hours of the
        generation range — the consumer's fire window — with the previous
        snapshot as the delta baseline. Do not "smooth" this: the two-
        snapshot delta IS the fixture.
        """
        entry = kwargs.get("slo_entry") or {}
        le = kwargs.get("le")
        les = self._histogram_les(entry)
        baseline = int(entry.get("baseline_per_hour", 0))
        hour_index = self._hour_index(start)
        hot_remaining = self._hot_hours_remaining(entry, hour_index)
        count = baseline * (hour_index + 1)
        if hot_remaining and self._le_covers(le, entry.get("hot_le"), les):
            count += int(entry.get("hot_count", 0)) * self._hot_hours_so_far(entry, hour_index)
        data = {
            "hc_cluster_id": self.hcp_slo.get("hc_cluster_id"),
            "window_start": start,
            "window_end": end,
            "verb_group": entry.get("verb_group"),
            "le": le,
            "bucket_count": count,
            "collected_at": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": self.hcp_slo.get("source", "kubernetes"),
        }
        row.update(data)
        return row

    def _gen_hcp_apitax_rows(self, **kwargs):
        """Generate api-tax rows: one cumulative snapshot per hour per le."""
        for hour in self.hours:
            start = hour.get("start")
            end = hour.get("end")
            for entry in self.hcp_apitax.get("webhooks", []):
                for le in self._histogram_les(entry):
                    row = self._init_data_row(start, end, **kwargs)
                    row = self._update_data(row, start, end, apitax_entry=entry, le=le, **kwargs)
                    yield row

    def _update_hcp_apitax_data(self, row, start, end, **kwargs):
        """Fill one api-tax row; totals denormalize onto the +Inf row only."""
        entry = kwargs.get("apitax_entry") or {}
        le = kwargs.get("le")
        les = self._histogram_les(entry)
        baseline = int(entry.get("baseline_per_hour", 0))
        hour_index = self._hour_index(start)
        hot_remaining = self._hot_hours_remaining(entry, hour_index)
        count = baseline * (hour_index + 1)
        if hot_remaining and self._le_covers(le, entry.get("hot_le"), les):
            count += int(entry.get("hot_count", 0))
        total = rejected = ""
        if le == "+Inf":
            total = int(entry.get("total_per_hour", 0)) * (hour_index + 1)
            rejected = int(entry.get("rejected_per_hour", 0)) * (hour_index + 1)
        data = {
            "webhook_name": entry.get("webhook_name"),
            "window_start": start,
            "window_end": end,
            "le": le,
            "bucket_count": count,
            "total_count": total,
            "rejected_count": rejected,
            "collected_at": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": self.hcp_apitax.get("source", "kubernetes"),
        }
        row.update(data)
        return row

    @staticmethod
    def _histogram_les(entry):
        """The finite bounds plus the +Inf overflow row, formatted as emitted."""
        les = [str(float(le)) for le in entry.get("le_buckets", [])]
        les.append("+Inf")
        return les

    def _hour_index(self, start):
        """0-based hour offset from the generation start."""
        return int((start - self.start_date).total_seconds() // 3600)

    def _hot_hours_remaining(self, entry, hour_index):
        """Whether this hour is inside the final hot window (1) or not (0)."""
        hot = int(entry.get("hot_final_hours", 0))
        if hot <= 0:
            return 0
        total_hours = len(self.hours)
        return 1 if hour_index >= total_hours - hot else 0

    def _hot_hours_so_far(self, entry, hour_index):
        """Hot hours elapsed up to this one (cumulative hot mass)."""
        hot = int(entry.get("hot_final_hours", 0))
        if hot <= 0:
            return 0
        total_hours = len(self.hours)
        return hour_index - (total_hours - hot) + 1

    def _le_covers(self, le, hot_le, les):
        """Whether le sits at or above the hot bound (hot mass lands there)."""
        if le == "+Inf":
            return True
        try:
            return float(le) >= float(hot_le)
        except (TypeError, ValueError):
            return False

    def _generate_hourly_data(self, **kwargs):
        """Create hourly data."""
        report_type = kwargs.get(REPORT_TYPE)
        method = self.ocp_report_generation.get(report_type).get("_generate_hourly_data")
        return method(**kwargs)

    def generate_data(self, report_type=None):
        """Responsibile for generating data."""
        meta = {REPORT_TYPE: report_type}
        return self._generate_hourly_data(**meta)
