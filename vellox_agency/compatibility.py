"""Runtime compatibility gate for the vellox_agency app.

Declares the supported Frappe / ERPNext / Frappe HR (hrms) v16 ranges, verified
against the delivery benches (TESTED_VERSIONS). The app moved from v15 to v16 on
2026-11-30, before go-live; v15 is no longer supported. Frappe HR is required
from [P4-102]: staff, holidays and leave live there (capacity plan, P4-29).
"""

import frappe
from frappe.exceptions import ValidationError
from packaging.specifiers import SpecifierSet
from packaging.version import Version

FRAPPE_SUPPORTED = ">=16.61.0,<17"
ERPNEXT_SUPPORTED = ">=16.61.0,<17"
HRMS_SUPPORTED = ">=16.60.0,<17"

TESTED_VERSIONS = {"frappe": "16.61.0", "erpnext": "16.61.0", "hrms": "16.60.1"}

_installed_versions: dict[str, str] = {}


def _version(app: str) -> str:
	if app in _installed_versions:
		return _installed_versions[app]
	from importlib.metadata import PackageNotFoundError
	from importlib.metadata import version as dist_version

	try:
		return dist_version(app)
	except PackageNotFoundError:
		return ""


def _check(app: str, specifier: str) -> None:
	current = _version(app)
	if not current:
		raise ValidationError(
			f"App '{app}' is required by vellox_agency but is not installed. "
			f"Install it with: bench get-app {app} --branch version-16, "
			f"then bench --site <site> install-app {app}"
		)
	if Version(current) not in SpecifierSet(specifier):
		raise ValidationError(
			f"{app} {current} is not supported by vellox_agency. "
			f"Supported range: {specifier}. "
			f"Switch with: bench switch-to-branch version-16 {app} && bench update."
		)


def validate_runtime_compatibility() -> None:
	_check("frappe", FRAPPE_SUPPORTED)
	_check("erpnext", ERPNEXT_SUPPORTED)
	_check("hrms", HRMS_SUPPORTED)
