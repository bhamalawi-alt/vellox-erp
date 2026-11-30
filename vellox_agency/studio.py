"""Vellox Studio: the simple app at /vellox (design approved 2026-11-30).

The app works on ERPNext's own records: Projects, Tasks, Employees and Users.
It adds one field, the board column of a Task, kept in step with the Task's
status so the full ERP and the app always agree:

    To do <-> Open, In progress <-> Working, In review <-> Pending Review,
    Done <-> Completed

ERPNext marks late tasks "Overdue" every night. That changes the status but not
the column: the app shows a late task as a red label in its own column.

Who sees what comes from the existing job access rules (security.py): every
read goes through frappe.get_list / has_permission, so a team member sees only
the projects they are a member of.
"""

import frappe
from frappe import _

COLUMNS = ("To do", "In progress", "In review", "Done")
COLUMN_STATUS = {"To do": "Open", "In progress": "Working", "In review": "Pending Review", "Done": "Completed"}
STATUS_COLUMN = {"Open": "To do", "Working": "In progress", "Pending Review": "In review", "Completed": "Done"}

OWNER_ROLES = frozenset({"System Manager", "Agency Manager"})
MANAGER_ROLES = frozenset({"Vellox Project Manager", "Vellox Operations", "Projects Manager"})
# Who may add people and change their access in the app.
PEOPLE_ROLES = OWNER_ROLES
# Jobs offered on the People screen, in the order shown (security.JOB_PROFILES keys).
PEOPLE_JOBS = ("Team Member", "Project Manager", "Sales", "Finance", "Operations", "Agency Manager")

COLUMN_FIELD = {
	"fieldname": "custom_vellox_column",
	"label": "Board Column",
	"fieldtype": "Select",
	"options": "\n" + "\n".join(COLUMNS),
	"insert_after": "status",
	"description": "The task's column on the Vellox board. Kept in step with Status.",
}


def setup_studio_fields() -> None:
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	create_custom_fields({"Task": [COLUMN_FIELD]}, update=True)


def column_for(status: str | None, current: str | None = None) -> str | None:
	"""The board column a status belongs in. Overdue and Cancelled keep the current column."""
	if status in STATUS_COLUMN:
		return STATUS_COLUMN[status]
	if status == "Template":
		return None
	return current or "To do"


def sync_column_and_status(doc, method=None) -> None:
	"""Task before_validate: a moved card sets the status; a changed status moves the card.

	Runs before ERPNext's validate so its checks (unfinished dependencies before
	Completed, completion date) still apply to a move made in the app.
	"""
	if doc.get("is_template"):
		doc.custom_vellox_column = None
		return
	before = None if doc.is_new() else doc.get_doc_before_save()
	old_column = before.get("custom_vellox_column") if before else None
	status_changed = bool(before) and doc.status != before.status
	column = doc.get("custom_vellox_column")
	if column in COLUMN_STATUS and column != old_column and not status_changed:
		target = COLUMN_STATUS[column]
		if not (target == "Open" and doc.status == "Overdue"):
			doc.status = target
		return
	doc.custom_vellox_column = column_for(doc.status, column)


def roles(user: str | None = None) -> set[str]:
	user = user or frappe.session.user
	if user == "Administrator":
		return {"Administrator", "System Manager"}
	return set(frappe.get_roles(user))


def mode_for(user: str | None = None) -> str:
	"""owner, manager or member: decides the menu and the home screen."""
	held = roles(user)
	if held & OWNER_ROLES:
		return "owner"
	if held & MANAGER_ROLES:
		return "manager"
	return "member"


def require_people_access() -> None:
	if not roles() & PEOPLE_ROLES:
		frappe.throw(_("Only the owner can add people or change their access."), frappe.PermissionError)
