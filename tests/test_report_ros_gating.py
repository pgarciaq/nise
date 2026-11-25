"""ROS-family emission gating and the storage cost file's identity (#928/#931).

#928: without a ROS mode, no ROS-family file is emitted. The VM ROS
generator declares its report types unconditionally (it ignores the ROS
flags), so a template carrying it in cost mode used to leak ros-* files
into the payload — a shape no real producer sends (the KMO omits the
ros-* files entirely when ROS collection is off; koku aborts the whole
manifest on their header-only variants).

#931: the storage cost file keeps its KMO identity
(cm-openshift-storage-usage-YYYYMM.N.csv) in manifest.files — the real
KMO writes it under that name (collector.go volFilePrefix) and koku's
ROS_EXTRA_PATTERNS forwards it from manifest.files to the ROS processor.
The generic numbered-report name would erase both the cost-type identity
and the forwarding match, and leaving the rows only in a numbered report
keeps them invisible to ROS (the PVC recommendation data path).
"""

import csv
import datetime
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from nise.report import ocp_create_report

# The columns the ROS storage parser (librobne/csv/parse_pvc.go) requires.
ROS_STORAGE_REQUIRED_COLUMNS = (
    "interval_start",
    "interval_end",
    "namespace",
    "pod",
    "vm_name",
    "persistentvolumeclaim",
    "persistentvolume",
    "storageclass",
    "persistentvolumeclaim_capacity_bytes",
    "persistentvolumeclaim_capacity_byte_seconds",
    "volume_request_storage_byte_seconds",
    "persistentvolumeclaim_usage_byte_seconds",
)


class ROSGatingTestCase(unittest.TestCase):
    """Shared harness: generate a payload locally and read its manifest."""

    def _generate_payload(self, options_overrides):
        tmpdir = tempfile.mkdtemp()
        payload_dir = os.path.join(tmpdir, "payload")
        os.makedirs(payload_dir)
        prev_tempdir = tempfile.tempdir
        prev_cwd = os.getcwd()
        tempfile.tempdir = tmpdir
        os.chdir(tmpdir)
        try:
            options = {
                "start_date": datetime.datetime(2026, 10, 25),
                "end_date": datetime.datetime(2026, 10, 26),
                "ocp_cluster_id": "test-ros-gating",
                "insights_upload": payload_dir,
                "write_monthly": True,
                **options_overrides,
            }
            with patch("nise.report.post_payload_to_ingest_service", return_value=None):
                ocp_create_report(options)
        finally:
            os.chdir(prev_cwd)
            tempfile.tempdir = prev_tempdir
        manifests = []
        payload_files = {}
        for root, _dirs, files in os.walk(payload_dir):
            for f in files:
                payload_files[f] = os.path.join(root, f)
                if f == "manifest.json":
                    manifests.append(os.path.join(root, f))
        self.assertTrue(manifests, "payload extraction must produce manifest.json")
        with open(manifests[0]) as handle:
            manifest = json.load(handle)
        return manifest, payload_files


class CostModeOmitsROSFilesTestCase(ROSGatingTestCase):
    """#928: cost mode never emits ROS-family files."""

    def test_vm_generator_template_emits_no_ros_files(self):
        """A template carrying the VM ROS generator, without a ROS mode, emits no ros-* files.

        The generator declares the ROS VM trio unconditionally; before #928
        the report layer registered those declarations in cost mode and
        emitted populated/header-only ros-* files into the payload. The
        template carries a cost generator too, so the payload itself is
        populated — only the ROS family must be absent.
        """
        manifest, payload_files = self._generate_payload(
            {
                "static_report_data": {
                    "generators": [
                        {"OCPGenerator": {"start_date": "2026-10-25", "end_date": "2026-10-26"}},
                        {"OCPVirtualMachineGenerator": {"start_date": "2026-10-25", "end_date": "2026-10-26"}},
                    ]
                },
            }
        )
        ros_entries = manifest.get("resource_optimization_files") or []
        self.assertEqual([], ros_entries, "cost mode must not list ROS-family files in the manifest (#928)")
        leaked = [f for f in payload_files if f.startswith("ros-openshift-") or "ocp_ros_" in f]
        self.assertEqual([], leaked, f"cost mode leaked ROS-family files into the payload: {leaked} (#928)")

    def test_ros_mode_still_emits_vm_files(self):
        """--ros-ocp-info keeps the VM ROS files (the gating must not over-suppress)."""
        manifest, _ = self._generate_payload(
            {
                "static_report_data": {
                    "generators": [
                        {"OCPVirtualMachineGenerator": {"start_date": "2026-10-25", "end_date": "2026-10-26"}}
                    ]
                },
                "ros_ocp_info": True,
            }
        )
        ros_entries = manifest.get("resource_optimization_files") or []
        self.assertTrue(
            any("vm-usage" in e or "ocp_ros_vm_usage" in e for e in ros_entries),
            f"ros mode must still emit the VM ROS files: {ros_entries}",
        )


class StorageCostFileIdentityTestCase(ROSGatingTestCase):
    """#931: the storage cost file keeps its KMO identity in manifest.files."""

    def test_storage_file_rides_manifest_files_under_cm_name(self):
        """The storage file is a cm-openshift-storage-usage entry in manifest.files."""
        manifest, payload_files = self._generate_payload({})
        files = manifest.get("files") or []
        storage_entries = [f for f in files if f.startswith("cm-openshift-storage-usage-")]
        self.assertTrue(
            storage_entries,
            f"no cm-openshift-storage-usage entry in manifest.files: {files} (#931)",
        )
        self.assertTrue(
            any(f in payload_files for f in storage_entries),
            "the manifest's storage entry must exist in the payload",
        )

    def test_storage_file_columns_match_ros_parser(self):
        """The storage CSV carries the columns the ROS storage parser requires."""
        _manifest, payload_files = self._generate_payload({})
        storage_paths = [p for f, p in payload_files.items() if f.startswith("cm-openshift-storage-usage-")]
        self.assertTrue(storage_paths, "no storage file in the payload")
        with open(storage_paths[0]) as handle:
            reader = csv.DictReader(handle)
            header = reader.fieldnames or []
            rows = list(reader)
        missing = [c for c in ROS_STORAGE_REQUIRED_COLUMNS if c not in header]
        self.assertEqual([], missing, f"storage CSV is missing ROS parser columns: {missing} (#931)")
        self.assertTrue(rows, "the storage CSV must carry rows")

    def test_numbered_reports_carry_no_storage_rows(self):
        """The storage rows ride only the cm- file — no numbered report duplicates them.

        A numbered report carrying storage rows would double-ingest them in
        koku's cost pipeline once the cm- file also lands in manifest.files.
        """
        _manifest, payload_files = self._generate_payload({})
        numbered = [p for f, p in payload_files.items() if "_openshift_report." in f and f.endswith(".csv")]
        self.assertTrue(numbered, "the payload must carry numbered cost reports")
        for path in numbered:
            with open(path) as handle:
                header = handle.readline()
            self.assertNotIn(
                "persistentvolumeclaim,",
                header,
                f"{os.path.basename(path)} carries storage rows — the storage rows must ride only the cm- file (#931)",
            )


if __name__ == "__main__":
    unittest.main()
