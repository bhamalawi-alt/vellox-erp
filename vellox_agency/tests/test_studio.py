"""The Vellox Studio app's calls (round 1: projects, people, tasks)."""

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, nowdate

from vellox_agency.api import studio
from vellox_agency.security import JOB_PROFILES

OWNER = "studio-owner@example.com"
PM = "studio-pm@example.com"
MEMBER = "studio-member@example.com"
OTHER = "studio-other@example.com"
WEB = "Vellox — Web Development"


def _user(email, *roles):
	if not frappe.db.exists("User", email):
		frappe.get_doc(
			{"doctype": "User", "email": email, "first_name": email.split("@")[0], "send_welcome_email": 0}
		).insert(ignore_permissions=True)
	frappe.get_doc("User", email).add_roles(*roles)
	return email


class TestStudio(FrappeTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		from vellox_agency.security import apply_baseline
		from vellox_agency.tests.test_offer_builder import _bootstrap_erpnext_test_fixtures

		_bootstrap_erpnext_test_fixtures()
		apply_baseline()
		_user(OWNER, *JOB_PROFILES["Agency Manager"])
		_user(PM, *JOB_PROFILES["Project Manager"])
		_user(MEMBER, *JOB_PROFILES["Team Member"])
		_user(OTHER, *JOB_PROFILES["Team Member"])

	def tearDown(self):
		frappe.set_user("Administrator")

	def _project(self, members=()):
		frappe.set_user("Administrator")
		name = studio.new_project(WEB, title=f"Studio test {frappe.generate_hash(length=6)}")["project"]
		if members:
			doc = frappe.get_doc("Project", name)
			for user in members:
				doc.append("users", {"user": user})
			doc.save(ignore_permissions=True)
		return name

	def _tasks(self, project):
		return frappe.get_all(
			"Task",
			filters={"project": project, "parent_task": ["is", "not set"]},
			fields=["name", "subject", "status", "custom_vellox_column", "custom_vellox_stage"],
			order_by="creation asc",
		)

	# ------------------------------------------------------------ column and status

	def test_new_tasks_start_in_to_do(self):
		tasks = self._tasks(self._project())
		self.assertTrue(tasks)
		self.assertEqual({t.custom_vellox_column for t in tasks}, {"To do"})

	def test_moving_a_card_sets_the_status_and_back(self):
		first = self._tasks(self._project())[0]
		for column, status in (("In progress", "Working"), ("In review", "Pending Review"), ("Done", "Completed")):
			studio.update_task(first.name, {"column": column})
			self.assertEqual(frappe.db.get_value("Task", first.name, "status"), status)
		# A status changed in the full ERP moves the card.
		doc = frappe.get_doc("Task", first.name)
		doc.status = "Working"
		doc.save()
		self.assertEqual(doc.custom_vellox_column, "In progress")

	def test_a_task_cannot_be_done_before_the_one_it_waits_for(self):
		second = self._tasks(self._project())[1]
		with self.assertRaises(frappe.ValidationError) as caught:
			studio.update_task(second.name, {"column": "Done"})
		self.assertIn("first", str(caught.exception))
		self.assertNotEqual(frappe.db.get_value("Task", second.name, "status"), "Completed")

	def test_a_late_task_keeps_its_column_and_shows_late(self):
		project = self._project()
		first = self._tasks(project)[0]
		studio.update_task(first.name, {"column": "In progress", "due": add_days(nowdate(), -2)})
		frappe.get_doc("Task", first.name).update_status()  # ERPNext's nightly overdue run
		self.assertEqual(frappe.db.get_value("Task", first.name, "status"), "Overdue")
		card = next(t for t in studio.board(project)["tasks"] if t["name"] == first.name)
		self.assertEqual(card["column"], "In progress")
		self.assertTrue(card["late"])

	# ------------------------------------------------------------ board and stages

	def test_board_shows_the_four_website_stages_in_order(self):
		data = studio.board(self._project())
		self.assertEqual(
			[s["name"] for s in data["project"]["stages"]],
			["Architecture", "Build", "Launch", "Iterate"],
		)
		self.assertEqual(data["project"]["stages"][0]["state"], "current")
		self.assertEqual(data["columns"], ["To do", "In progress", "In review", "Done"])

	def test_finishing_a_stage_moves_the_track_on(self):
		project = self._project()
		tasks = self._tasks(project)
		first_stage = tasks[0].custom_vellox_stage
		for t in [t for t in tasks if t.custom_vellox_stage == first_stage]:
			studio.update_task(t.name, {"column": "Done"})
		stages = studio.board(project)["project"]["stages"]
		self.assertEqual([s["state"] for s in stages[:2]], ["done", "current"])

	def test_steps_must_be_ticked_before_the_card_is_done(self):
		first = self._tasks(self._project())[0]
		panel = studio.add_task(subject="Collect logins", parent=first.name)
		self.assertEqual([s["subject"] for s in panel["steps"]], ["Collect logins"])
		with self.assertRaises(frappe.ValidationError):
			studio.update_task(first.name, {"column": "Done"})
		panel = studio.set_step_done(panel["steps"][0]["name"], 1)
		self.assertTrue(panel["steps"][0]["done"])
		studio.update_task(first.name, {"column": "Done"})
		self.assertEqual(frappe.db.get_value("Task", first.name, "status"), "Completed")
		# Steps are not cards on the board.
		self.assertNotIn("Collect logins", [t["subject"] for t in studio.board(frappe.db.get_value("Task", first.name, "project"))["tasks"]])

	def test_comments_show_on_the_panel(self):
		first = self._tasks(self._project())[0]
		panel = studio.add_comment(first.name, "Client sent <b>logos</b>")
		self.assertEqual(panel["comments"][-1]["text"], "Client sent <b>logos</b>")

	# ------------------------------------------------------------ who sees what

	def test_team_members_see_only_their_projects(self):
		mine = self._project(members=[MEMBER])
		other = self._project()
		frappe.set_user(MEMBER)
		self.assertEqual(studio.boot()["mode"], "member")
		names = [p["name"] for p in studio.projects()]
		self.assertIn(mine, names)
		self.assertNotIn(other, names)
		with self.assertRaises(frappe.PermissionError):
			studio.board(other)
		with self.assertRaises(frappe.PermissionError):
			studio.overview()
		with self.assertRaises(frappe.PermissionError):
			studio.people()

	def test_assigning_someone_new_adds_them_to_the_project(self):
		project = self._project()
		first = self._tasks(project)[0]
		frappe.set_user(PM)
		panel = studio.set_assignees(first.name, [MEMBER, OTHER])
		self.assertEqual({a["user"] for a in panel["assignees"]}, {MEMBER, OTHER})
		members = {row.user for row in frappe.get_doc("Project", project).users}
		self.assertTrue({MEMBER, OTHER} <= members)
		panel = studio.set_assignees(first.name, [OTHER])
		self.assertEqual([a["user"] for a in panel["assignees"]], [OTHER])
		frappe.set_user(OTHER)
		work = studio.my_work()
		self.assertIn(first.name, [t["name"] for group in work.values() for t in group])

	def test_overview_for_the_owner(self):
		project = self._project(members=[MEMBER])
		frappe.set_user(OWNER)
		boot = studio.boot()
		self.assertEqual(boot["mode"], "owner")
		self.assertTrue(boot["can_manage_people"])
		self.assertTrue(boot["sees_profit"])
		data = studio.overview()
		row = next(p for p in data["projects"] if p["name"] == project)
		self.assertIn("profit", row)
		self.assertEqual(row["current_stage"], "Architecture")

	def test_project_managers_do_not_get_profit_or_people(self):
		self._project()
		frappe.set_user(PM)
		boot = studio.boot()
		self.assertEqual(boot["mode"], "manager")
		self.assertFalse(boot["can_manage_people"])
		self.assertFalse(boot["sees_profit"])
		self.assertTrue(all("profit" not in p for p in studio.overview()["projects"]))

	# ------------------------------------------------------------ people & access

	def test_owner_adds_a_team_member_with_projects(self):
		project = self._project()
		email = f"studio-new-{frappe.generate_hash(length=6)}@example.com"
		frappe.set_user(OWNER)
		studio.add_person(
			"Nour Test",
			email,
			"Team Member",
			role="Designer",
			projects=[project],
			gender=frappe.get_all("Gender", pluck="name")[0],
			date_of_birth="1995-05-05",
			send_invite=0,
		)
		self.assertTrue(set(JOB_PROFILES["Team Member"]) <= set(frappe.get_roles(email)))
		self.assertEqual(frappe.db.get_value("Employee", {"user_id": email}, "designation"), "Designer")
		self.assertIn(email, {row.user for row in frappe.get_doc("Project", project).users})
		person = next(p for p in studio.people()["people"] if p["user"] == email)
		self.assertEqual(person["job"], "Team Member")
		self.assertEqual(person["projects"], [project])

		studio.set_access(email, job="Project Manager", projects=[])
		held = set(frappe.get_roles(email))
		self.assertIn("Vellox Project Manager", held)
		self.assertNotIn("Vellox Team Member", held)
		self.assertNotIn(email, {row.user for row in frappe.get_doc("Project", project).users})

	def test_only_the_owner_adds_people(self):
		frappe.set_user(PM)
		with self.assertRaises(frappe.PermissionError):
			studio.add_person("X", "studio-x@example.com", "Team Member")
