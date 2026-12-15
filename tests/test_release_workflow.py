from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github/workflows/release.yml"
CI_WORKFLOW = ROOT / ".github/workflows/ci.yml"
RELEASE_MANIFEST = ROOT / "distribution/release-manifest.json"


class ReleaseWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.workflow = WORKFLOW.read_text(encoding="utf-8")
        self.ci_workflow = CI_WORKFLOW.read_text(encoding="utf-8")
        self.manifest = json.loads(RELEASE_MANIFEST.read_text(encoding="utf-8"))

    def test_javascript_actions_use_node24_compatible_majors(self) -> None:
        combined = self.ci_workflow + self.workflow
        self.assertNotIn("actions/checkout@v4", combined)
        self.assertNotIn("actions/setup-python@v5", combined)
        checkout_refs = re.findall(r"uses: actions/checkout@([0-9a-f]{40}) # v7", combined)
        python_refs = re.findall(r"uses: actions/setup-python@([0-9a-f]{40}) # v7", combined)
        self.assertEqual(len(checkout_refs), 5)
        self.assertEqual(len(python_refs), 2)
        self.assertEqual(len(set(checkout_refs)), 1)
        self.assertEqual(len(set(python_refs)), 1)

    def test_release_metadata_is_selected_from_the_manifest_and_tag(self) -> None:
        self.assertNotIn("docs/evidence/v3/", self.workflow)
        self.assertNotIn("--notes-file docs/releases/v3.0.0.md", self.workflow)
        self.assertIn("distribution/release-manifest.json", self.workflow)
        self.assertIn("manifest['release']['stableVersion']", self.workflow)
        self.assertIn("manifest['evidence']['activeRoot']", self.workflow)
        self.assertIn("for artifact in manifest['artifacts']", self.workflow)
        self.assertIn("source_commit=subprocess.check_output", self.workflow)
        self.assertIn("qualification['releaseState']='release'", self.workflow)
        self.assertIn("'sourceCommit': source_commit", self.workflow)
        self.assertIn("json.dumps(qualification, indent=2) + '\\n'", self.workflow)
        self.assertIn("'\\n'.join(lines)", self.workflow)
        self.assertIn('gh release edit "$NOXFORGE_RELEASE_REF" --draft=false', self.workflow)
        self.assertIn('gh release delete "$NOXFORGE_RELEASE_REF" --yes', self.workflow)
        self.assertIn('gh release delete "$staging_ref" --yes', self.workflow)
        self.assertIn('non-manifest release payload', self.workflow)
        self.assertIn("'rev-parse',", self.workflow)
        self.assertIn("f'refs/tags/{requested_ref}^{{commit}}'", self.workflow)
        self.assertIn('staging_ref:', self.workflow)
        self.assertIn('NOXFORGE_STAGING_REF: ${{ inputs.staging_ref }}', self.workflow)
        self.assertIn('NOXFORGE_RELEASE_REF: ${{ inputs.ref }}', self.workflow)
        self.assertIn('staging_ref="$NOXFORGE_STAGING_REF"', self.workflow)
        self.assertNotIn('staging_ref="${{ inputs.staging_ref }}"', self.workflow)
        self.assertIn("safe replacement requires a pre-created staging_ref input", self.workflow)
        self.assertIn("staging_ref must differ from the release ref", self.workflow)
        self.assertIn('git ls-remote --exit-code origin "refs/tags/$staging_ref"', self.workflow)
        self.assertIn('staging tag does not exist:', self.workflow)
        self.assertIn('git fetch origin "refs/tags/$staging_ref:refs/tags/$staging_ref"', self.workflow)
        self.assertIn('refs/tags/$NOXFORGE_RELEASE_REF^{commit}', self.workflow)
        self.assertIn('refs/tags/$staging_ref^{commit}', self.workflow)
        self.assertIn('staging tag does not resolve to the release commit:', self.workflow)
        self.assertIn('if gh release view "$staging_ref" >/dev/null 2>&1; then', self.workflow)
        self.assertIn('gh release create "$staging_ref" release/* --draft --verify-tag', self.workflow)
        self.assertIn('NOXFORGE_NOTES_FILE=distribution/kde-store/changelog.md', self.workflow)

    def test_public_release_refuses_development_versions(self) -> None:
        self.assertIn("public releases require stable VERSION", self.workflow)
        self.assertIn("re.fullmatch(r'[0-9]+\\.[0-9]+\\.[0-9]+'", self.workflow)

    def test_build_and_publish_jobs_follow_manifest_artifacts(self) -> None:
        self.assertNotIn('test "${#assets[@]}" -eq 6', self.workflow)
        self.assertIn("for artifact in manifest['artifacts']", self.workflow)
        self.assertIn("required={item['filename'] for item in m['artifacts']}", self.workflow)
        filenames = {item["filename"] for item in self.manifest["artifacts"]}
        self.assertGreater(len(filenames), 6)
        self.assertEqual(len(filenames), len(self.manifest["artifacts"]))
        for name in ("qualification.json", "automated-gate.md", "SHA256SUMS"):
            self.assertIn(name, filenames if name != "SHA256SUMS" else self.workflow)
        self.assertIn("sha256sum --check SHA256SUMS", self.workflow)

    def test_release_checks_built_source_and_store_checksums_before_packaging(self) -> None:
        build_start = self.workflow.index("python3 scripts/build.py --mode all --skip-tests")
        package_start = self.workflow.index("rpmbuild -bb", build_start)
        checks = self.workflow[build_start:package_start]
        self.assertIn("python3 scripts/validate_release_manifest.py", checks)
        self.assertIn("sha256sum --check ../distribution/kde-store/SHA256SUMS", checks)

    def test_release_bundle_remains_available_to_the_publish_job(self) -> None:
        self.assertRegex(self.workflow, r"uses: actions/upload-artifact@[0-9a-f]{40} # v4")
        self.assertRegex(self.workflow, r"uses: actions/download-artifact@[0-9a-f]{40} # v4")
        self.assertIn("retention-days: 3", self.workflow)


if __name__ == "__main__":
    unittest.main()
