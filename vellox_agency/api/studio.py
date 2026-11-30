"""Calls behind the Vellox Studio app at /vellox (round 1: projects, people, tasks).

Every read goes through frappe.get_list or a document permission check, so the
job access rules in security.py decide what each person sees. Money appears
only as the profit colour and percentages, for the jobs that already read them.
"""

import html
import json

import frappe
from frappe import _
from frappe.utils import add_days, cint, escape_html, getdate, nowdate, strip_html

from vellox_agency.studio import (
	COLUMNS,
	PEOPLE_JOBS,
	PEOPLE_ROLES,
	mode_for,
	require_people_access,
	roles,
)

OPEN = ("Completed", "Cancelled", "Template")  # statuses that are not open work
TASK_FIELDS = [
	"name",
	"subject",
	"project",
	"status",
	"custom_vellox_column as column",
	"custom_vellox_stage as stage",
	"custom_vellox_default_role as role",
	"exp_end_date as due",
	"is_milestone",
	"is_group",
	"parent_task",
	"priority",
	"_assign",
	"creation",
]


# ---------------------------------------------------------------- helpers


def _loads(value):
	if isinstance(value, str):
		try:
			return json.loads(value)
		except ValueError:
			return value
	return value


def _today():
	return getdate(nowdate())


def _day(value) -> str | None:
	"""A date for the app. Task dates are date-and-time in v16; the app works in days."""
	return str(getdate(value)) if value else None


def _is_late(task) -> bool:
	return bool(task.get("due")) and task.get("status") not in OPEN and getdate(task["due"]) < _today()


def _column(task) -> str:
	from vellox_agency.studio import column_for

	return task.get("column") or column_for(task.get("status")) or "To do"


def _people(users) -> dict[str, dict]:
	users = {u for u in users if u}
	if not users:
		return {}
	rows = frappe.get_all(
		"User", filters={"name": ["in", list(users)]}, fields=["name", "full_name", "user_image"]
	)
	return {r.name: {"user": r.name, "name": r.full_name or r.name, "image": r.user_image} for r in rows}


def _assignees(task) -> list[str]:
	value = task.get("_assign")
	return [u for u in (frappe.parse_json(value) if value else []) or [] if u]


def _sees_profit() -> bool:
	from vellox_agency.profit import PROFIT_READERS

	return bool(roles() & {*PROFIT_READERS, "System Manager"})


def _can(doctype: str, ptype: str, doc=None) -> bool:
	return bool(frappe.has_permission(doctype, ptype, doc=doc))


def _stage_order(tasks) -> list[str]:
	"""Stages in the order the project's tasks were created (the template's order)."""
	order = []
	for task in sorted(tasks, key=lambda t: t.get("creation")):
		stage = task.get("stage")
		if stage and stage not in order:
			order.append(stage)
	return order


def _stages(tasks) -> list[dict]:
	"""The stage track: done and total per stage, and which stage is current."""
	result, current_found = [], False
	for stage in _stage_order(tasks):
		rows = [t for t in tasks if t.get("stage") == stage and t.get("status") != "Cancelled"]
		done = sum(1 for t in rows if t.get("status") == "Completed")
		state = "done" if rows and done == len(rows) else "upcoming"
		if state != "done" and not current_found:
			state, current_found = "current", True
		result.append({"name": stage, "done": done, "total": len(rows), "state": state})
	return result


def _top_level_tasks(projects: list[str]) -> list[dict]:
	if not projects:
		return []
	return frappe.get_list(
		"Task",
		filters={"project": ["in", projects], "status": ["!=", "Template"], "parent_task": ["is", "not set"]},
		fields=TASK_FIELDS,
		order_by="creation asc",
		limit_page_length=0,
	)


def _project_summary(project, tasks, profit=None) -> dict:
	live = [t for t in tasks if t.status != "Cancelled"]
	stages = _stages(live)
	current = next((s["name"] for s in stages if s["state"] == "current"), None)
	summary = {
		"name": project.name,
		"title": project.project_name,
		"customer": project.customer,
		"status": project.status,
		"due": project.expected_end_date,
		"health": project.get("custom_vellox_health"),
		"manager": project.get("custom_vellox_project_manager"),
		"stages": stages,
		"current_stage": current,
		"tasks_total": len(live),
		"tasks_done": sum(1 for t in live if t.status == "Completed"),
		"late": sum(1 for t in live if _is_late(t)),
		"in_review": sum(1 for t in live if _column(t) == "In review" and t.status not in OPEN),
	}
	if profit is not None:
		summary["profit"] = profit
	return summary


def _projects(status: str = "Open") -> list[dict]:
	filters = {"status": status} if status else {}
	projects = frappe.get_list(
		"Project",
		filters=filters,
		fields=[
			"name",
			"project_name",
			"customer",
			"status",
			"expected_end_date",
			"custom_vellox_health",
			"custom_vellox_project_manager",
		],
		order_by="modified desc",
		limit_page_length=0,
	)
	names = [p.name for p in projects]
	by_project: dict[str, list] = {}
	for task in _top_level_tasks(names):
		by_project.setdefault(task.project, []).append(task)
	profits = {}
	if _sees_profit() and names:
		profits = {
			r.name: {
				"signal": r.custom_vellox_profit_signal,
				"budget_used": r.custom_vellox_budget_used,
				"margin_drift": r.custom_vellox_margin_drift,
				"checked_on": r.custom_vellox_profit_checked_on,
			}
			for r in frappe.get_all(
				"Project",
				filters={"name": ["in", names]},
				fields=[
					"name",
					"custom_vellox_profit_signal",
					"custom_vellox_budget_used",
					"custom_vellox_margin_drift",
					"custom_vellox_profit_checked_on",
				],
			)
		}
	return [_project_summary(p, by_project.get(p.name, []), profits.get(p.name)) for p in projects]


def _card(task, people, steps=None, comments=None) -> dict:
	steps = steps or {}
	return {
		"name": task.name,
		"subject": task.subject,
		"project": task.get("project"),
		"status": task.status,
		"column": _column(task),
		"stage": task.get("stage"),
		"role": task.get("role"),
		"due": _day(task.get("due")),
		"late": _is_late(task),
		"milestone": cint(task.get("is_milestone")),
		"priority": task.get("priority"),
		"assignees": [people.get(u, {"user": u, "name": u}) for u in _assignees(task)],
		"steps_done": steps.get("done", 0),
		"steps_total": steps.get("total", 0),
		"comments": (comments or {}).get(task.name, 0),
	}


def _step_counts(parents: list[str]) -> dict[str, dict]:
	if not parents:
		return {}
	counts: dict[str, dict] = {}
	for row in frappe.get_list(
		"Task",
		filters={"parent_task": ["in", parents], "status": ["!=", "Cancelled"]},
		fields=["parent_task", "status"],
		limit_page_length=0,
	):
		entry = counts.setdefault(row.parent_task, {"done": 0, "total": 0})
		entry["total"] += 1
		entry["done"] += row.status == "Completed"
	return counts


def _comment_counts(tasks: list[str]) -> dict[str, int]:
	if not tasks:
		return {}
	from collections import Counter

	return Counter(
		frappe.get_all(
			"Comment",
			filters={"reference_doctype": "Task", "reference_name": ["in", tasks], "comment_type": "Comment"},
			pluck="reference_name",
		)
	)


def _member_row(user: str) -> dict:
	# ERPNext emails new members a link to the full ERP's project form; people
	# added here work in Vellox Studio, and its My work screen lists the project.
	return {"user": user, "welcome_email_sent": 1}


def _member_users(project_doc) -> list[str]:
	return [row.user for row in project_doc.get("users") or [] if row.user]


def _job_of(held: set[str]) -> str | None:
	from vellox_agency.security import JOB_PROFILES

	# The first role of each profile names the job (Vellox Sales, Agency Manager...).
	for job in sorted(JOB_PROFILES, key=lambda j: j != "Agency Manager"):
		if JOB_PROFILES[job][0] in held:
			return job
	return None


# ---------------------------------------------------------------- app start


@frappe.whitelist()
def boot() -> dict:
	"""Who is signed in and which parts of the app they get."""
	user = frappe.session.user
	if user == "Guest":
		frappe.throw(_("Please sign in."), frappe.PermissionError)
	held = roles(user)
	full_name = frappe.db.get_value("User", user, "full_name") or user
	from vellox_agency.acceptance import CREATION_ROLES
	from vellox_agency.studio import OWNER_ROLES

	return {
		"user": user,
		"name": full_name,
		"image": frappe.db.get_value("User", user, "user_image"),
		"mode": mode_for(user),
		"can_manage_people": bool(held & PEOPLE_ROLES),
		"can_create_projects": bool(held & {*CREATION_ROLES, "Administrator"}),
		"sees_profit": _sees_profit(),
		# The full ERP stays one link away for the owner and finance (design v2).
		"full_erp": bool(held & {*OWNER_ROLES, "Vellox Finance"}),
		"columns": list(COLUMNS),
	}


# ---------------------------------------------------------------- overview


@frappe.whitelist()
def overview() -> dict:
	"""Owner and manager home: project health, team load and what waits on them."""
	if mode_for() == "member":
		frappe.throw(_("The overview is for the owner and managers."), frappe.PermissionError)
	projects = _projects("Open")
	visible = [p["name"] for p in projects]
	review = [
		t
		for t in _top_level_tasks(visible)
		if _column(t) == "In review" and t.status not in OPEN
	]
	people = _people(u for t in review for u in _assignees(t))
	titles = {p["name"]: p["title"] for p in projects}
	waiting = {
		"reviews": [
			{**_card(t, people), "project_title": titles.get(t.project)} for t in review[:20]
		],
		"quotes": _count_if_allowed(
			"Quotation", {"docstatus": 0, "custom_vellox_approval_status": "Pending"}
		),
		"changes": _count_if_allowed("Vellox Change Request", {"status": "Under Review"}),
	}
	return {
		"totals": {
			"projects": len(projects),
			"late": sum(p["late"] for p in projects),
			"in_review": len(review),
			"at_risk": sum(
				1
				for p in projects
				if p["health"] in ("At Risk", "Off Track") or (p.get("profit") or {}).get("signal") == "Red"
			),
		},
		"projects": projects,
		"team": _team_load(),
		"waiting": waiting,
	}


def _count_if_allowed(doctype: str, filters: dict) -> int | None:
	if not frappe.db.exists("DocType", doctype) or not _can(doctype, "read"):
		return None
	try:
		return len(frappe.get_list(doctype, filters=filters, pluck="name", limit_page_length=500))
	except frappe.PermissionError:
		return None


def _team_load() -> list[dict]:
	from vellox_agency.capacity import week_capacity

	staff = frappe.get_all(
		"Employee",
		filters={"status": "Active", "user_id": ["is", "set"]},
		fields=["name", "employee_name", "user_id", "designation", "image"],
		order_by="employee_name asc",
	)
	if not staff:
		return []
	open_tasks = frappe.get_all(
		"Task",
		filters={"status": ["not in", OPEN], "_assign": ["is", "set"]},
		fields=["name", "status", "exp_end_date as due", "_assign"],
		limit_page_length=0,
	)
	team = []
	for person in staff:
		mine = [t for t in open_tasks if person.user_id in _assignees(t)]
		row = {
			"employee": person.name,
			"user": person.user_id,
			"name": person.employee_name,
			"role": person.designation,
			"image": person.image,
			"open": len(mine),
			"late": sum(1 for t in mine if _is_late(t)),
			"available_hours": None,
			"booked_hours": None,
		}
		try:
			week = week_capacity(person.name, nowdate())
			row["available_hours"] = week["available_hours"]
			row["booked_hours"] = week["confirmed_hours"]
		except Exception:
			# No holiday list yet for this person: show tasks only.
			frappe.clear_last_message()
		team.append(row)
	return team


# ---------------------------------------------------------------- projects


@frappe.whitelist()
def projects(status: str = "Open") -> list[dict]:
	return _projects(status if status in ("Open", "Completed", "Cancelled", "") else "Open")


@frappe.whitelist()
def services() -> list[dict]:
	"""The services a new project can start from, with their four stages."""
	from vellox_agency.setup.practice_templates import SERVICE_STAGES

	return [
		{"template": name, "label": name.removeprefix("Vellox — "), "stages": list(stages)}
		for name, stages in SERVICE_STAGES.items()
		if frappe.db.exists("Project Template", name)
	]


@frappe.whitelist(methods=["POST"])
def new_project(service: str, title: str | None = None, customer: str | None = None, due: str | None = None):
	"""Start a project from a service: its stages and starter tasks come with it."""
	from vellox_agency.acceptance import create_project_from_template
	from vellox_agency.setup.practice_templates import SERVICE_STAGES

	if service not in SERVICE_STAGES:
		frappe.throw(_("Pick one of the Vellox services."))
	name = create_project_from_template(service, customer)["project"]
	doc = frappe.get_doc("Project", name)
	if title and title.strip():
		from vellox_agency.acceptance import _unique_project_name

		doc.project_name = _unique_project_name(title.strip())
	if due:
		doc.expected_end_date = getdate(due)
	doc.save(ignore_permissions=True)  # creation rights were checked above
	return {"project": doc.name}


@frappe.whitelist()
def board(project: str) -> dict:
	"""One project's board: stage track, columns and cards."""
	doc = frappe.get_doc("Project", project)
	doc.check_permission("read")
	tasks = _top_level_tasks([project])
	names = [t.name for t in tasks]
	steps = _step_counts([t.name for t in tasks if t.is_group])
	comments = _comment_counts(names)
	members = _member_users(doc)
	people = _people([*members, *(u for t in tasks for u in _assignees(t))])
	summary = _project_summary(doc, tasks)
	summary["description"] = strip_html(doc.get("notes") or "")
	return {
		"project": summary,
		"columns": list(COLUMNS),
		"tasks": [_card(t, people, steps.get(t.name), comments) for t in tasks if t.status != "Cancelled"],
		"members": [people.get(u, {"user": u, "name": u}) for u in members],
		"can_edit_project": _can("Project", "write", doc),
		"can_add_tasks": _can("Task", "create"),
	}


@frappe.whitelist()
def assignable_people(project: str) -> list[dict]:
	"""People who can take a task on this project: its members, plus all staff for managers."""
	doc = frappe.get_doc("Project", project)
	doc.check_permission("read")
	users = set(_member_users(doc))
	if _can("Project", "write", doc):
		users |= set(
			frappe.get_all(
				"Employee", filters={"status": "Active", "user_id": ["is", "set"]}, pluck="user_id"
			)
		)
	people = _people(users)
	return sorted(people.values(), key=lambda p: p["name"].lower())


# ---------------------------------------------------------------- tasks


def _task_doc(name: str, ptype: str = "read"):
	doc = frappe.get_doc("Task", name)
	doc.check_permission(ptype)
	return doc


@frappe.whitelist()
def task(name: str) -> dict:
	"""Everything the task panel shows."""
	doc = _task_doc(name)
	steps = frappe.get_list(
		"Task",
		filters={"parent_task": name, "status": ["!=", "Cancelled"]},
		fields=["name", "subject", "status"],
		order_by="creation asc",
		limit_page_length=0,
	)
	waiting_on = []
	for row in doc.get("depends_on") or []:
		status = frappe.db.get_value("Task", row.task, "status")
		if status not in ("Completed", "Cancelled") and row.task not in {s.name for s in steps}:
			waiting_on.append({"name": row.task, "subject": row.subject or row.task, "status": status})
	comments = frappe.get_all(
		"Comment",
		filters={"reference_doctype": "Task", "reference_name": name, "comment_type": "Comment"},
		fields=["name", "owner", "content", "creation"],
		order_by="creation asc",
	)
	row = frappe._dict(
		doc.as_dict(),
		column=doc.get("custom_vellox_column"),
		stage=doc.get("custom_vellox_stage"),
		role=doc.get("custom_vellox_default_role"),
		due=doc.exp_end_date,
		_assign=frappe.db.get_value("Task", name, "_assign"),  # kept by ToDo, not on the loaded doc
	)
	people = _people([*_assignees(row), *(c.owner for c in comments)])
	card = _card(row, people)
	stages = _stage_order(_top_level_tasks([doc.project])) if doc.project else []
	hours_left = None
	if doc.meta.get_field("custom_vellox_remaining_hours") and doc.has_permlevel_access_to(
		"custom_vellox_remaining_hours"
	):
		hours_left = doc.get("custom_vellox_remaining_hours")
	return {
		**card,
		"description": doc.description or "",
		"project_title": frappe.db.get_value("Project", doc.project, "project_name") if doc.project else None,
		"stages": stages,
		"hours_left": hours_left,
		"can_edit": _can("Task", "write", doc),
		"can_set_hours": bool(
			doc.meta.get_field("custom_vellox_remaining_hours")
			and doc.has_permlevel_access_to("custom_vellox_remaining_hours", permission_type="write")
		),
		"steps": [{"name": s.name, "subject": s.subject, "done": s.status == "Completed"} for s in steps],
		"waiting_on": waiting_on,
		"comments": [
			{
				"name": c.name,
				"by": people.get(c.owner, {"user": c.owner, "name": c.owner}),
				"text": html.unescape(strip_html(c.content or "")),
				"when": c.creation,
			}
			for c in comments
		],
	}


EDITABLE = {
	"subject": "subject",
	"description": "description",
	"column": "custom_vellox_column",
	"stage": "custom_vellox_stage",
	"due": "exp_end_date",
	"priority": "priority",
	"hours_left": "custom_vellox_remaining_hours",
}


@frappe.whitelist(methods=["POST"])
def update_task(name: str, changes) -> dict:
	"""Change a task from the board or the panel: column, stage, due date, title..."""
	changes = _loads(changes) or {}
	unknown = set(changes) - set(EDITABLE)
	if unknown:
		frappe.throw(_("These task fields cannot be changed here: {0}").format(", ".join(sorted(unknown))))
	doc = _task_doc(name, "write")
	if "column" in changes and changes["column"] not in COLUMNS:
		frappe.throw(_("Unknown column {0}.").format(changes["column"]))
	if changes.get("column") == "Done":
		_check_can_finish(doc)
	if "hours_left" in changes and not doc.has_permlevel_access_to(
		"custom_vellox_remaining_hours", permission_type="write"
	):
		frappe.throw(_("Only project managers change the hours left."), frappe.PermissionError)
	for key, value in changes.items():
		if key == "subject" and not (value or "").strip():
			frappe.throw(_("A task needs a title."))
		doc.set(EDITABLE[key], (value or None) if key in ("due", "stage") else value)
	doc.save()
	return task(name)


def _check_can_finish(doc) -> None:
	"""Say in plain words what is still open, before ERPNext refuses the move."""
	for row in doc.get("depends_on") or []:
		status, subject = frappe.db.get_value("Task", row.task, ["status", "subject"])
		if status not in ("Completed", "Cancelled"):
			if frappe.db.get_value("Task", row.task, "parent_task") == doc.name:
				frappe.throw(_("Tick off every step first: \"{0}\" is still open.").format(subject))
			frappe.throw(_("Finish \"{0}\" first. This task waits for it.").format(subject))


@frappe.whitelist(methods=["POST"])
def add_task(
	project: str | None = None,
	subject: str = "",
	stage: str | None = None,
	column: str = "To do",
	parent: str | None = None,
) -> dict:
	"""Add a card to a board, or a step (subtask) to a card when parent is given."""
	subject = (subject or "").strip()
	if not subject:
		frappe.throw(_("A task needs a title."))
	if parent:
		parent_doc = _task_doc(parent, "write")
		project = parent_doc.project
		stage = parent_doc.get("custom_vellox_stage")
		column = "To do"
		if not parent_doc.is_group:
			parent_doc.is_group = 1
			parent_doc.save()
	if project:
		frappe.get_doc("Project", project).check_permission("read")
	doc = frappe.new_doc("Task")
	doc.subject = subject[:140]
	doc.project = project
	doc.parent_task = parent
	doc.custom_vellox_stage = stage or None
	doc.custom_vellox_column = column if column in COLUMNS else "To do"
	doc.insert()
	return task(parent) if parent else task(doc.name)


@frappe.whitelist(methods=["POST"])
def set_step_done(name: str, done) -> dict:
	"""Tick or untick a step; returns the parent task's panel."""
	doc = _task_doc(name, "write")
	doc.custom_vellox_column = "Done" if cint(done) else "To do"
	doc.save()
	return task(doc.parent_task) if doc.parent_task else task(name)


@frappe.whitelist(methods=["POST"])
def delete_step(name: str) -> dict:
	doc = _task_doc(name, "write")
	parent = doc.parent_task
	if not parent:
		frappe.throw(_("Only steps can be removed here."))
	doc.status = "Cancelled"
	doc.save()
	return task(parent)


@frappe.whitelist(methods=["POST"])
def set_assignees(name: str, users) -> dict:
	"""Make the task's assignees exactly these people.

	Someone outside the project is first added as a member, when the caller may
	change the project; otherwise the job rules refuse the assignment.
	"""
	from frappe.desk.form import assign_to

	users = [u for u in (_loads(users) or []) if u]
	doc = _task_doc(name, "write")
	current = set(_assignees(doc))
	wanted = set(users)
	if doc.project and wanted - current:
		project = frappe.get_doc("Project", doc.project)
		missing = [u for u in wanted - current if u not in _member_users(project)]
		if missing and _can("Project", "write", project):
			for user in missing:
				project.append("users", _member_row(user))
			project.save()
	for user in current - wanted:
		assign_to.remove("Task", name, user)
	if wanted - current:
		assign_to.add({"doctype": "Task", "name": name, "assign_to": sorted(wanted - current)})
	return task(name)


@frappe.whitelist(methods=["POST"])
def add_comment(name: str, text: str) -> dict:
	text = (text or "").strip()
	if not text:
		frappe.throw(_("Write something first."))
	doc = _task_doc(name)
	doc.add_comment("Comment", escape_html(text))
	return task(name)


# ---------------------------------------------------------------- my work


@frappe.whitelist()
def my_work() -> dict:
	"""The signed-in person's tasks: late, this week, later, waiting for review, recently done."""
	user = frappe.session.user
	literal = user.replace("%", "\\%").replace("_", "\\_")
	tasks = frappe.get_list(
		"Task",
		filters={"_assign": ["like", f'%"{literal}"%'], "status": ["!=", "Template"]},
		fields=TASK_FIELDS,
		order_by="exp_end_date asc, creation asc",
		limit_page_length=0,
	)
	# Recently finished tasks have their assignment closed; show this week's.
	since = add_days(_today(), -7)
	done = frappe.get_list(
		"Task",
		filters={"completed_by": user, "status": "Completed", "completed_on": [">=", since]},
		fields=TASK_FIELDS,
		limit_page_length=20,
	)
	titles = {
		p.name: p.project_name
		for p in frappe.get_list(
			"Project",
			filters={"name": ["in", list({t.project for t in [*tasks, *done] if t.project}) or [""]]},
			fields=["name", "project_name"],
		)
	}
	people = _people(u for t in tasks for u in _assignees(t))
	week_end = add_days(_today(), 7)
	groups = {"late": [], "this_week": [], "later": [], "in_review": [], "done": []}
	seen = set()
	for t in tasks:
		if t.status in ("Cancelled",):
			continue
		card = {**_card(t, people), "project_title": titles.get(t.project)}
		seen.add(t.name)
		if t.status == "Completed":
			groups["done"].append(card)
		elif card["column"] == "In review":
			groups["in_review"].append(card)
		elif card["late"]:
			groups["late"].append(card)
		elif t.due and getdate(t.due) <= week_end:
			groups["this_week"].append(card)
		else:
			groups["later"].append(card)
	for t in done:
		if t.name not in seen:
			groups["done"].append({**_card(t, people), "project_title": titles.get(t.project)})
	return groups


# ---------------------------------------------------------------- people & access


@frappe.whitelist()
def people() -> dict:
	"""Everyone with a login, their job, work role and projects (owner only)."""
	require_people_access()
	users = frappe.get_all(
		"User",
		filters={"user_type": "System User", "name": ["not in", ["Administrator", "Guest"]]},
		fields=["name", "full_name", "enabled", "last_login", "user_image"],
		order_by="full_name asc",
	)
	names = [u.name for u in users]
	role_rows = frappe.get_all(
		"Has Role", filters={"parenttype": "User", "parent": ["in", names or [""]]}, fields=["parent", "role"]
	)
	held: dict[str, set] = {}
	for r in role_rows:
		held.setdefault(r.parent, set()).add(r.role)
	employees = {
		e.user_id: e
		for e in frappe.get_all(
			"Employee",
			filters={"user_id": ["in", names or [""]]},
			fields=["name", "user_id", "designation", "status", "date_of_joining"],
		)
	}
	open_projects = frappe.get_all(
		"Project", filters={"status": "Open"}, fields=["name", "project_name"], order_by="project_name asc"
	)
	project_titles = {p.name: p.project_name for p in open_projects}
	membership: dict[str, list] = {}
	for row in frappe.get_all(
		"Project User",
		filters={"parenttype": "Project", "parent": ["in", list(project_titles) or [""]]},
		fields=["parent", "user"],
	):
		membership.setdefault(row.user, []).append(row.parent)
	from vellox_agency.setup.roles_rates import delivery_roles

	return {
		"people": [
			{
				"user": u.name,
				"name": u.full_name or u.name,
				"image": u.user_image,
				"enabled": cint(u.enabled),
				"invited_only": not u.last_login,
				"job": "Owner" if "System Manager" in held.get(u.name, set()) else _job_of(held.get(u.name, set())),
				"role": (employees.get(u.name) or {}).get("designation"),
				"employee": (employees.get(u.name) or {}).get("name"),
				"projects": sorted(membership.get(u.name, []), key=lambda p: project_titles.get(p, p)),
			}
			for u in users
		],
		"jobs": list(PEOPLE_JOBS),
		"roles": delivery_roles(),
		"projects": [{"name": p.name, "title": p.project_name} for p in open_projects],
		"genders": frappe.get_all("Gender", pluck="name"),
	}


def _set_job(user_doc, job: str) -> None:
	from vellox_agency.security import JOB_PROFILES

	if job not in PEOPLE_JOBS:
		frappe.throw(_("Unknown job {0}.").format(job))
	every_job_role = {r for roles_ in JOB_PROFILES.values() for r in roles_}
	keep = set(JOB_PROFILES[job])
	user_doc.remove_roles(*(every_job_role - keep))
	user_doc.add_roles(*keep)


def _set_projects(user: str, wanted: list[str]) -> None:
	"""Make the user a member of exactly these open projects.

	ERPNext un-shares a project when a member is removed, and only an
	administrator may delete those shares, so the saves run as Administrator
	once the owner check has passed.
	"""
	wanted = set(wanted or [])
	caller = frappe.session.user
	frappe.set_user("Administrator")
	try:
		for name in frappe.get_all("Project", filters={"status": "Open"}, pluck="name"):
			doc = frappe.get_doc("Project", name)
			members = _member_users(doc)
			if name in wanted and user not in members:
				doc.append("users", _member_row(user))
				doc.save()
			elif name not in wanted and user in members:
				doc.set("users", [row for row in doc.users if row.user != user])
				doc.save()
	finally:
		frappe.set_user(caller)


@frappe.whitelist(methods=["POST"])
def add_person(
	full_name: str,
	email: str,
	job: str,
	role: str | None = None,
	projects=None,
	gender: str | None = None,
	date_of_birth: str | None = None,
	start_date: str | None = None,
	send_invite=1,
) -> dict:
	"""Add someone to the team: their login, their staff record and their projects."""
	require_people_access()
	from frappe.utils import validate_email_address

	full_name, email = (full_name or "").strip(), (email or "").strip().lower()
	if not full_name:
		frappe.throw(_("Type the person's name."))
	if not validate_email_address(email):
		frappe.throw(_("Type a valid email address."))
	if frappe.db.exists("User", email):
		frappe.throw(_("{0} already has a login. Change their access instead.").format(email))
	if job not in PEOPLE_JOBS:
		frappe.throw(_("Pick a job."))
	first, _sep, last = full_name.partition(" ")
	user = frappe.get_doc(
		{
			"doctype": "User",
			"email": email,
			"first_name": first,
			"last_name": last or None,
			"user_type": "System User",
			"send_welcome_email": cint(send_invite),
			# Signing in opens Vellox Studio (hooks.add_to_apps_screen), not the full ERP.
			"default_app": "vellox_studio",
		}
	)
	user.flags.no_welcome_mail = not cint(send_invite)
	# The owner check above stands in for User and Employee rights, which the
	# Agency Manager job does not carry in the full ERP.
	user.flags.ignore_permissions = True
	user.insert()
	_set_job(user, job)
	company = frappe.defaults.get_global_default("company") or frappe.db.get_value("Company", {}, "name")
	if company and gender and date_of_birth:
		employee = frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": first,
				"last_name": last or None,
				"company": company,
				"gender": gender,
				"date_of_birth": getdate(date_of_birth),
				"date_of_joining": getdate(start_date or nowdate()),
				"designation": role or None,
				"user_id": email,
				"status": "Active",
			}
		)
		employee.insert(ignore_permissions=True)
	_set_projects(email, _loads(projects) or [])
	return {"user": email}


@frappe.whitelist(methods=["POST"])
def set_access(user: str, job: str | None = None, projects=None, role: str | None = None, enabled=None) -> dict:
	"""Change someone's job, work role, projects, or turn their login off."""
	require_people_access()
	if user in ("Administrator", "Guest", frappe.session.user):
		frappe.throw(_("You cannot change your own access here."))
	doc = frappe.get_doc("User", user)
	doc.flags.ignore_permissions = True
	if "System Manager" in {r.role for r in doc.roles}:
		frappe.throw(_("The owner's access is changed in the full ERP."))
	if job:
		_set_job(doc, job)
	if enabled is not None:
		doc.enabled = cint(enabled)
		doc.save()
	if role is not None:
		employee = frappe.db.get_value("Employee", {"user_id": user}, "name")
		if employee:
			emp = frappe.get_doc("Employee", employee)
			emp.designation = role or None
			emp.save(ignore_permissions=True)
	if projects is not None:
		_set_projects(user, _loads(projects) or [])
	return {"user": user}
