app_name = "bulk_bpo"
app_title = "Bulk BPO Upload"
app_publisher = "Aryan"
app_description = "Bulk BPO Upload"
app_email = "aryan@example.com"
app_license = "mit"

# Apps
# ------------------

# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "bulk_bpo",
# 		"logo": "/assets/bulk_bpo/logo.png",
# 		"title": "Bulk BPO Upload",
# 		"route": "/bulk_bpo",
# 		"has_permission": "bulk_bpo.api.permission.has_app_permission"
# 	}
# ]

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/bulk_bpo/css/bulk_bpo.css"
# app_include_js = "/assets/bulk_bpo/js/bulk_bpo.js"

# include js, css files in header of web template
# web_include_css = "/assets/bulk_bpo/css/bulk_bpo.css"
# web_include_js = "/assets/bulk_bpo/js/bulk_bpo.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "bulk_bpo/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
# doctype_js = {"doctype" : "public/js/doctype.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "bulk_bpo/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "bulk_bpo.utils.jinja_methods",
# 	"filters": "bulk_bpo.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "bulk_bpo.install.before_install"
# after_install = "bulk_bpo.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "bulk_bpo.uninstall.before_uninstall"
# after_uninstall = "bulk_bpo.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "bulk_bpo.utils.before_app_install"
# after_app_install = "bulk_bpo.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "bulk_bpo.utils.before_app_uninstall"
# after_app_uninstall = "bulk_bpo.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "bulk_bpo.build.after_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "bulk_bpo.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"bulk_bpo.tasks.all"
# 	],
# 	"daily": [
# 		"bulk_bpo.tasks.daily"
# 	],
# 	"hourly": [
# 		"bulk_bpo.tasks.hourly"
# 	],
# 	"weekly": [
# 		"bulk_bpo.tasks.weekly"
# 	],
# 	"monthly": [
# 		"bulk_bpo.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "bulk_bpo.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "bulk_bpo.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "bulk_bpo.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "bulk_bpo.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["bulk_bpo.utils.before_request"]
# after_request = ["bulk_bpo.utils.after_request"]

# Job Events
# ----------
# before_job = ["bulk_bpo.utils.before_job"]
# after_job = ["bulk_bpo.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"bulk_bpo.auth.validate"
# ]

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

