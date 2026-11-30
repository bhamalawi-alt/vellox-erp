"""Vellox practice delivery templates ([P3-24]; website stages 2026-11-30).

Each service on velloxstudio.com gets an idempotently-managed ERPNext Project
Template. Its plan follows the four stages that service's page shows, in
order; each stage holds a few starter tasks and ends in a milestone task. The
steps (stage / phase / milestone / dependency / role / duration) live on a
Vellox-owned child table so they survive into real Projects as a valid Task
graph. Project managers edit the starter tasks on each project.

Durations follow the website where it gives one (Brand Strategy 4-6 weeks,
Brand Identity 6-10, UX 4-12, ERP 6-16); the rest are Vellox's starting
estimates for the owner to correct.
"""

import frappe

STEPS_DOCTYPE = "Vellox Practice Step"

# The four website stages of each service, in order.
SERVICE_STAGES = {
	"Vellox — Brand Strategy": ("Discovery", "Research", "Positioning Workshop", "Strategy Document"),
	"Vellox — Brand Identity": ("Exploration", "Refinement", "System Design", "Brand Book"),
	"Vellox — User Experience Design": (
		"Research & Discovery",
		"Information Architecture",
		"High-Fidelity Design",
		"Design Specs & Handoff",
	),
	"Vellox — Visual Content": ("Creative Direction", "Pre-Production", "Shoot", "Post-Production"),
	"Vellox — Web Development": ("Architecture", "Build", "Launch", "Iterate"),
	"Vellox — eCommerce": ("Commerce Strategy", "Build & Migrate", "Launch & Verify", "CRO Program"),
	"Vellox — Web and Mobile Applications": ("Platform Strategy", "Design & Build", "Submit & Launch", "Iterate"),
	"Vellox — ERP Consulting & Implementation": (
		"Discover",
		"Configure & Build",
		"Migrate & Go Live",
		"Support & Improve",
	),
}

# Starter tasks per stage: (subject, phase, default_role, est_days). The last
# task of each stage is that stage's milestone. Each task depends on the one
# before it, so the plan runs stage by stage.
_STARTER_TASKS = {
	"Vellox — Brand Strategy": [
		[("Kick-off and brief", "Discovery", "Project Manager", 1), ("Stakeholder and customer interviews", "Discovery", "Strategist", 4), ("Discovery findings signed off", "Discovery", "Strategist", 1)],
		[("Market sizing and competitor analysis", "Discovery", "Strategist", 4), ("Audience segmentation", "Discovery", "Strategist", 3), ("Research summary shared", "Discovery", "Strategist", 1)],
		[("Prepare positioning workshop", "Design", "Strategist", 2), ("Run leadership workshop", "Design", "Strategist", 1), ("Positioning statement agreed", "Design", "Strategist", 1)],
		[("Write strategy playbook", "Design", "Strategist", 6), ("Client walkthrough", "Design", "Project Manager", 1), ("Strategy document approved", "Launch", "Project Manager", 1)],
	],
	"Vellox — Brand Identity": [
		[("Kick-off and moodboards", "Discovery", "Project Manager", 2), ("Three visual directions", "Design", "Art Director", 8), ("Direction chosen with client", "Design", "Art Director", 1)],
		[("Logo refinement", "Design", "Designer", 6), ("Colour and type", "Design", "Designer", 3), ("Logo and palette approved", "Design", "Art Director", 1)],
		[("Identity system and tokens", "Build", "Designer", 8), ("Templates and applications", "Build", "Designer", 4), ("System approved", "Build", "Art Director", 1)],
		[("Brand book PDF", "Launch", "Designer", 4), ("Figma library", "Launch", "Designer", 2), ("Identity package handed over", "Launch", "Art Director", 1)],
	],
	"Vellox — User Experience Design": [
		[("User interviews", "Discovery", "UX Researcher", 5), ("Analytics review and competitive teardown", "Discovery", "UX Researcher", 3), ("Research findings shared", "Discovery", "UX Researcher", 1)],
		[("Sitemap and user flows", "Design", "UX Designer", 4), ("Low-fidelity wireframes", "Design", "UX Designer", 4), ("Wireframes approved", "Design", "UX Designer", 1)],
		[("High-fidelity screens", "Design", "UI Designer", 12), ("Clickable prototype", "Build", "UX Designer", 3), ("Usability test and design approval", "Build", "UX Designer", 2)],
		[("Component specs", "Launch", "UI Designer", 3), ("Figma library and handoff notes", "Launch", "UX Designer", 2), ("Engineering handoff complete", "Launch", "UX Designer", 1)],
	],
	"Vellox — Visual Content": [
		[("Moodboard and shot list", "Discovery", "Producer", 2), ("Creative brief", "Discovery", "Producer", 1), ("Brief approved", "Discovery", "Producer", 1)],
		[("Casting, locations and props", "Build", "Producer", 3), ("Schedule and crew", "Build", "Producer", 1), ("Production ready", "Build", "Producer", 1)],
		[("Shoot day", "Build", "Producer", 2), ("Selects shared with client", "Build", "Editor", 1), ("Selects approved", "Build", "Producer", 1)],
		[("Retouching and colour grading", "Launch", "Editor", 5), ("Format exports and asset library", "Launch", "Editor", 2), ("Final assets delivered", "Launch", "Editor", 1)],
	],
	"Vellox — Web Development": [
		[("Data model and stack decisions", "Discovery", "Tech Lead", 3), ("Deployment plan", "Discovery", "Tech Lead", 1), ("Architecture approved", "Discovery", "Tech Lead", 1)],
		[("Weekly builds and Friday demos", "Build", "Developer", 25), ("Content entry and CMS training", "Build", "Developer", 3), ("Build approved for launch", "Build", "Tech Lead", 1)],
		[("Staging, QA and performance", "Build", "QA Engineer", 5), ("Analytics, DNS cutover and monitoring", "Launch", "Tech Lead", 2), ("Site live", "Launch", "Tech Lead", 1)],
		[("First month of improvements", "Post-Launch", "Developer", 5), ("Retainer plan", "Post-Launch", "Project Manager", 1), ("Handover to retainer", "Post-Launch", "Project Manager", 1)],
	],
	"Vellox — eCommerce": [
		[("Business model audit and revenue targets", "Discovery", "Tech Lead", 3), ("Platform recommendation", "Discovery", "Tech Lead", 2), ("Commerce plan approved", "Discovery", "Tech Lead", 1)],
		[("Storefront build", "Build", "Developer", 20), ("Data migration and payments", "Build", "Developer", 8), ("Catalogue and checkout QA", "Build", "QA Engineer", 5)],
		[("Soft launch", "Launch", "Tech Lead", 2), ("Transaction monitoring", "Launch", "Tech Lead", 3), ("Store live", "Launch", "Tech Lead", 1)],
		[("A/B test plan", "Post-Launch", "Tech Lead", 2), ("First month of tests", "Post-Launch", "Developer", 5), ("First monthly revenue report", "Post-Launch", "Project Manager", 1)],
	],
	"Vellox — Web and Mobile Applications": [
		[("Product scope and platforms", "Discovery", "Product Manager", 4), ("Technical approach", "Discovery", "Tech Lead", 2), ("Scope approved", "Discovery", "Product Manager", 1)],
		[("App design", "Design", "UI Designer", 8), ("Sprint zero foundation", "Build", "Tech Lead", 6), ("Feature sprints", "Build", "Developer", 35)],
		[("Store submission", "Launch", "Tech Lead", 3), ("Phased rollout and crash monitoring", "Launch", "Tech Lead", 3), ("App released", "Launch", "Tech Lead", 1)],
		[("First monthly release", "Post-Launch", "Developer", 5), ("Retainer plan", "Post-Launch", "Product Manager", 1), ("Handover to retainer", "Post-Launch", "Product Manager", 1)],
	],
	"Vellox — ERP Consulting & Implementation": [
		[("Process mapping workshops", "Discovery", "ERP Consultant", 5), ("Module plan", "Discovery", "ERP Consultant", 2), ("Fixed-scope proposal approved", "Discovery", "Project Manager", 1)],
		[("Core setup on staging", "Build", "ERP Consultant", 10), ("Custom apps and integrations", "Build", "Developer", 15), ("Build approved on staging", "Build", "ERP Consultant", 1)],
		[("Trial imports and reconciliation", "Launch", "ERP Consultant", 6), ("User training", "Launch", "ERP Consultant", 4), ("Cut-over and go-live", "Launch", "ERP Consultant", 2)],
		[("Post-launch support window", "Post-Launch", "ERP Consultant", 10), ("Retainer plan", "Post-Launch", "Project Manager", 1), ("Handover to retainer", "Post-Launch", "Project Manager", 1)],
	],
}


def _build_steps(template_name: str) -> list[tuple]:
	steps = []
	for stage, tasks in zip(SERVICE_STAGES[template_name], _STARTER_TASKS[template_name], strict=True):
		for position, (subject, phase, role, days) in enumerate(tasks):
			is_milestone = 1 if position == len(tasks) - 1 else 0
			steps.append((subject, stage, phase, is_milestone, len(steps), role, days))
	return steps


# template -> [(subject, stage, phase, is_milestone, depends_on_step_1based, default_role, est_days)]
PRACTICE_TEMPLATES = {name: _build_steps(name) for name in SERVICE_STAGES}


def _ensure_step_child_doctype() -> None:
	frappe.reload_doctype(STEPS_DOCTYPE, force=True)


def setup_practice_templates() -> None:
	_ensure_step_child_doctype()
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	create_custom_fields(
		{
			"Project Template": [
				{
					"fieldname": "custom_vellox_steps",
					"label": "Practice Steps",
					"fieldtype": "Table",
					"options": STEPS_DOCTYPE,
					"insert_after": "tasks",
				}
			],
			"Task": [
				{
					"fieldname": "custom_vellox_default_role",
					"label": "Default Role",
					"fieldtype": "Data",
					"read_only": 1,
					"insert_after": "is_milestone",
				},
				{
					"fieldname": "custom_vellox_phase",
					"label": "Phase",
					"fieldtype": "Data",
					"read_only": 1,
					"insert_after": "custom_vellox_default_role",
				},
				{
					"fieldname": "custom_vellox_stage",
					"label": "Stage",
					"fieldtype": "Data",
					"description": "The service stage (website milestone) this task belongs to.",
					"insert_after": "custom_vellox_phase",
				},
			],
		},
		update=True,
	)
	for template_name, steps in PRACTICE_TEMPLATES.items():
		if frappe.db.exists("Project Template", template_name):
			tpl = frappe.get_doc("Project Template", template_name)
		else:
			tpl = frappe.new_doc("Project Template")
			tpl.template_name = template_name
			tpl.name = template_name
		tpl.set(
			"custom_vellox_steps",
			[
				{
					"subject": subject,
					"stage": stage,
					"phase": phase,
					"is_milestone": milestone,
					"depends_on_step": depends_on,
					"default_role": role,
					"est_days": days,
				}
				for subject, stage, phase, milestone, depends_on, role, days in steps
			],
		)
		tpl.flags.ignore_permissions = True
		# standard tasks grid is intentionally unused; steps carry the plan
		tpl.flags.ignore_mandatory = True
		frappe.flags.in_patch = True
		try:
			tpl.save()
		finally:
			frappe.flags.in_patch = False
	# link catalogue items to their practice template
	from vellox_agency.setup.commercial import PRACTICES

	for index, practice in enumerate(PRACTICES):
		template_name = list(PRACTICE_TEMPLATES)[index] if index < len(PRACTICE_TEMPLATES) else None
		if template_name:
			frappe.db.set_value(
				"Item", practice["item_code"], "custom_vellox_project_template", template_name
			)
	frappe.db.commit()


def get_steps(template_name: str) -> list[dict]:
	rows = frappe.get_all(
		STEPS_DOCTYPE,
		filters={"parent": template_name, "parenttype": "Project Template"},
		fields=["subject", "stage", "phase", "is_milestone", "depends_on_step", "default_role", "est_days", "idx"],
		order_by="idx asc",
	)
	return rows
