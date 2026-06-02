import csv
import io

import frappe
import pandas as pd
from frappe import _
from frappe.utils import flt, getdate, today

REQUIRED_COLUMNS = [
	"Supplier",
	"Company",
	"Item Code",
	"Quantity",
	"Rate",
	"From Date",
	"To Date",
]

TEMPLATE_COLUMNS = [
	"Blanket Order ID",
	"Supplier",
	"Company",
	"Item Code",
	"Item Name",
	"Quantity",
	"Rate",
	"From Date",
	"To Date",
	"Currency",
	"Warehouse",
	"Notes",
]

GROUP_COLUMNS_CREATE = ["Supplier", "Company", "Currency", "From Date", "To Date"]


def robust_read_csv(file_path):
	"""Reads a CSV file robustly, handling jagged rows and multiple encodings."""
	encodings = ["utf-8", "latin-1", "cp1252"]
	data = []

	for enc in encodings:
		try:
			with open(file_path, encoding=enc) as f:
				data = list(csv.reader(f))
			break
		except UnicodeDecodeError:
			continue

	if not data:
		raise frappe.ValidationError(_("Could not read CSV file with standard encodings."))

	max_cols = max(len(row) for row in data)
	padded_data = [row + [""] * (max_cols - len(row)) for row in data]
	return pd.DataFrame(padded_data)


def _read_file_to_dataframe(file_path):
	if file_path.endswith((".xlsx", ".xls")):
		return pd.read_excel(file_path)
	return robust_read_csv(file_path)


def _normalize_header(df):
	required_lower = [c.lower() for c in REQUIRED_COLUMNS]
	current_cols_lower = [str(c).strip().lower() for c in df.columns]

	if all(c in current_cols_lower for c in required_lower):
		df.columns = [str(c).strip() for c in df.columns]
		return df

	for i in range(min(10, len(df))):
		row_values = [str(x).strip().lower() for x in df.iloc[i].values]
		if all(c in row_values for c in required_lower):
			df.columns = [str(x).strip() for x in df.iloc[i].values]
			return df.iloc[i + 1 :].reset_index(drop=True)

	return df


def _ensure_optional_columns(df):
	if "Currency" not in df.columns:
		df["Currency"] = ""
	if "Blanket Order ID" not in df.columns:
		df["Blanket Order ID"] = ""
	return df


def parse_upload_file(file_url):
	"""Parse uploaded file and return a normalized dataframe."""
	file_doc = frappe.get_doc("File", {"file_url": file_url})
	file_path = file_doc.get_full_path()

	try:
		df = _read_file_to_dataframe(file_path)
	except Exception as e:
		frappe.log_error(title="Bulk BPO Parse Error", message=frappe.get_traceback())
		raise frappe.ValidationError(_("Invalid file format: {0}").format(str(e))) from e

	df = _normalize_header(df)
	required_lower = [c.lower() for c in REQUIRED_COLUMNS]
	current_cols_lower = [str(c).strip().lower() for c in df.columns]
	missing_cols = [c for c in REQUIRED_COLUMNS if c.lower() not in current_cols_lower]

	if missing_cols:
		raise frappe.ValidationError(
			_("Missing columns: {0}. Found columns: {1}").format(
				", ".join(missing_cols), ", ".join([str(c) for c in df.columns])
			)
		)

	df = _ensure_optional_columns(df)
	df = df.dropna(how="all").reset_index(drop=True)

	if df.empty:
		raise frappe.ValidationError(_("No data rows found in the file."))

	return df


def _cell_str(value):
	if pd.isna(value) or value is None:
		return ""
	if hasattr(value, "strftime"):
		return value.strftime("%Y-%m-%d")
	return str(value).strip()


def _parse_date(value):
	if pd.isna(value) or value == "" or value is None:
		return None
	try:
		return getdate(value)
	except Exception:
		return None


def validate_row(row, mode="Create"):
	"""Validate a single row. Returns error message or None."""
	errors = []

	supplier = _cell_str(row.get("Supplier"))
	company = _cell_str(row.get("Company"))
	item_code = _cell_str(row.get("Item Code"))

	if not supplier or not frappe.db.exists("Supplier", supplier):
		errors.append(_("Invalid Supplier"))
	if not company or not frappe.db.exists("Company", company):
		errors.append(_("Invalid Company"))
	if not item_code or not frappe.db.exists("Item", item_code):
		errors.append(_("Invalid Item Code"))

	try:
		qty = flt(row.get("Quantity"))
		if qty <= 0:
			errors.append(_("Quantity must be greater than 0"))
	except Exception:
		errors.append(_("Invalid Quantity"))

	try:
		rate = flt(row.get("Rate"))
		if rate < 0:
			errors.append(_("Rate cannot be negative"))
	except Exception:
		errors.append(_("Invalid Rate"))

	from_date = _parse_date(row.get("From Date"))
	to_date = _parse_date(row.get("To Date"))
	if not from_date or not to_date:
		errors.append(_("Missing or invalid From/To Date"))
	elif from_date > to_date:
		errors.append(_("From Date must be on or before To Date"))

	if mode == "Update":
		bpo_id = _cell_str(row.get("Blanket Order ID"))
		if not bpo_id:
			errors.append(_("Blanket Order ID is required for Update mode"))
		elif not frappe.db.exists("Blanket Order", bpo_id):
			errors.append(_("Invalid Blanket Order ID"))

	return " | ".join(errors) if errors else None


def _row_for_preview(row, mode):
	row_data = {col: _cell_str(row.get(col, "")) for col in row.index if col != "_errors"}
	row_data["_errors"] = validate_row(row, mode) or ""
	return row_data


def _validate_all_rows(df, mode):
	error_count = 0
	for _, row in df.iterrows():
		if validate_row(row, mode):
			error_count += 1
	return error_count


@frappe.whitelist()
def generate_template():
	"""Generate empty CSV template."""
	return _csv_response(TEMPLATE_COLUMNS, [], "Bulk_BPO_Upload_Template.csv")


@frappe.whitelist()
def generate_sample_csv():
	"""Generate a sample CSV using master data from the current site."""
	company = frappe.db.get_value("Company", {}, "name")
	if not company:
		frappe.throw(_("No Company found. Create a Company before using Bulk BPO Upload."))

	supplier = frappe.db.get_value("Supplier", {}, "name")
	if not supplier:
		frappe.throw(_("No Supplier found. Create a Supplier before using Bulk BPO Upload."))

	item = frappe.db.get_value(
		"Item", {"disabled": 0, "is_purchase_item": 1}, "name", order_by="creation asc"
	)
	if not item:
		item = frappe.db.get_value("Item", {"disabled": 0}, "name", order_by="creation asc")
	if not item:
		frappe.throw(_("No Item found. Create an Item before using Bulk BPO Upload."))

	item_name = frappe.db.get_value("Item", item, "item_name") or item
	currency = frappe.db.get_value("Company", company, "default_currency") or ""

	from_date = today()
	to_date = getdate(frappe.utils.add_days(from_date, 180))

	sample_row = {
		"Blanket Order ID": "",
		"Supplier": supplier,
		"Company": company,
		"Item Code": item,
		"Item Name": item_name,
		"Quantity": 100,
		"Rate": 2500,
		"From Date": from_date,
		"To Date": to_date,
		"Currency": currency,
		"Warehouse": "",
		"Notes": _("Sample row — ready to upload for supplier {0}").format(supplier),
	}

	return _csv_response(TEMPLATE_COLUMNS, [sample_row], "Bulk_BPO_Sample_Upload.csv")


def _csv_response(columns, rows, filename):
	output = io.StringIO()
	writer = csv.DictWriter(output, fieldnames=columns, extrasaction="ignore")
	writer.writeheader()
	for row in rows:
		writer.writerow({col: row.get(col, "") for col in columns})

	frappe.response["result"] = output.getvalue()
	frappe.response["type"] = "csv"
	frappe.response["doctype"] = "Bulk BPO Upload"
	frappe.local.response.filename = filename


@frappe.whitelist()
def validate_and_preview(file_url, mode="Create"):
	"""Parse and validate file. Returns preview of first 50 rows."""
	try:
		df = parse_upload_file(file_url)
		error_count = _validate_all_rows(df, mode)

		preview_data = []
		for _, row in df.head(50).iterrows():
			preview_data.append(_row_for_preview(row, mode))

		return {
			"status": "success",
			"total_rows": len(df),
			"error_count": error_count,
			"can_submit": error_count == 0 and len(df) > 0,
			"preview_data": preview_data,
		}
	except frappe.ValidationError as e:
		return {"status": "error", "message": str(e)}
	except Exception as e:
		frappe.log_error(title="Bulk BPO Preview Error", message=frappe.get_traceback())
		return {"status": "error", "message": str(e)}


@frappe.whitelist()
def initiate_upload(file_url, mode):
	"""Validate full file, create log, and enqueue background processing."""
	frappe.has_permission("Bulk BPO Upload Log", "create", throw=True)
	frappe.has_permission("Blanket Order", "create" if mode == "Create" else "write", throw=True)

	df = parse_upload_file(file_url)
	error_count = _validate_all_rows(df, mode)
	if error_count:
		frappe.throw(
			_("Cannot submit: {0} row(s) have validation errors. Fix the file and upload again.").format(
				error_count
			)
		)

	log_doc = frappe.get_doc(
		{
			"doctype": "Bulk BPO Upload Log",
			"upload_file": file_url,
			"mode": mode,
			"status": "Pending",
		}
	)
	log_doc.insert()
	frappe.db.commit()

	frappe.enqueue(
		"bulk_bpo.api.process_bulk_upload",
		queue="long",
		timeout=3600,
		log_name=log_doc.name,
		file_url=file_url,
		mode=mode,
	)

	return log_doc.name


def _check_duplicate_items(valid_items):
	item_codes = [_cell_str(row.get("Item Code")) for row in valid_items]
	if len(item_codes) != len(set(item_codes)):
		frappe.throw(_("Duplicate Item Code in the same Blanket Order group."))


def _build_bpo_items(valid_items):
	items = []
	for item_row in valid_items:
		items.append(
			{
				"item_code": _cell_str(item_row.get("Item Code")),
				"qty": flt(item_row.get("Quantity")),
				"rate": flt(item_row.get("Rate")),
			}
		)
	return items


def _create_blanket_order(supplier, company, from_date, to_date, valid_items):
	from_date = getdate(from_date)
	to_date = getdate(to_date)

	existing = frappe.db.exists(
		"Blanket Order",
		{
			"supplier": supplier,
			"company": company,
			"from_date": from_date,
			"to_date": to_date,
			"docstatus": ("<", 2),
		},
	)
	if existing:
		frappe.throw(
			_("An active Blanket Order already exists for Supplier {0} in this date range ({1}).").format(
				supplier, existing
			)
		)

	_check_duplicate_items(valid_items)

	bpo = frappe.new_doc("Blanket Order")
	bpo.supplier = supplier
	bpo.company = company
	bpo.blanket_order_type = "Purchasing"
	bpo.from_date = from_date
	bpo.to_date = to_date

	for row in _build_bpo_items(valid_items):
		bpo.append("items", row)

	bpo.insert()
	bpo.submit()
	return bpo.name, len(valid_items)


def _update_blanket_order(bpo_id, valid_items):
	_check_duplicate_items(valid_items)

	bpo = frappe.get_doc("Blanket Order", bpo_id)
	if bpo.docstatus == 1:
		frappe.throw(_("Cannot update submitted Blanket Order {0}. Cancel it first.").format(bpo_id))

	bpo.items = []
	for row in _build_bpo_items(valid_items):
		bpo.append("items", row)

	bpo.save()
	return bpo.name, len(valid_items)


def _serialize_failed_row(row, columns, error):
	return [_cell_str(row.get(c, "")) for c in columns] + [error]


def process_bulk_upload(log_name, file_url, mode):
	"""Background job to process the uploaded file."""
	log_doc = frappe.get_doc("Bulk BPO Upload Log", log_name)
	try:
		log_doc.db_set("status", "In Progress")

		df = parse_upload_file(file_url)
		total_rows = len(df)
		success_row_count = 0
		orders_created = 0
		failed_count = 0
		failed_rows = []

		if mode == "Update":
			df["_bpo_id"] = df["Blanket Order ID"].apply(_cell_str)
			group_iter = df.groupby("_bpo_id", dropna=False)
		else:
			df["Supplier"] = df["Supplier"].apply(_cell_str)
			df["Company"] = df["Company"].apply(_cell_str)
			df["Currency"] = df["Currency"].apply(_cell_str)
			df["From Date"] = df["From Date"].apply(_parse_date)
			df["To Date"] = df["To Date"].apply(_parse_date)
			group_iter = df.groupby(GROUP_COLUMNS_CREATE, dropna=False)

		for group_key, group in group_iter:
			valid_items = []
			for _, row in group.iterrows():
				row_err = validate_row(row, mode)
				if row_err:
					failed_rows.append({"row": row, "error": row_err})
					failed_count += 1
				else:
					valid_items.append(row)

			if not valid_items:
				continue

			try:
				if mode == "Create":
					supplier, company, currency, from_date, to_date = group_key
					_, row_count = _create_blanket_order(
						supplier, company, from_date, to_date, valid_items
					)
				else:
					bpo_id = _cell_str(group_key)
					_, row_count = _update_blanket_order(bpo_id, valid_items)

				success_row_count += row_count
				orders_created += 1
				frappe.db.commit()
			except Exception as e:
				frappe.db.rollback()
				error_msg = str(e)
				for item_row in valid_items:
					failed_rows.append({"row": item_row, "error": error_msg})
					failed_count += 1

		if failed_rows:
			failed_csv = io.StringIO()
			writer = csv.writer(failed_csv)
			cols = list(df.columns) + ["Error Reason"]
			writer.writerow(cols)
			for failed in failed_rows:
				writer.writerow(_serialize_failed_row(failed["row"], df.columns, failed["error"]))

			file_doc = frappe.get_doc(
				{
					"doctype": "File",
					"file_name": f"failed_rows_{log_name}.csv",
					"attached_to_doctype": "Bulk BPO Upload Log",
					"attached_to_name": log_name,
					"attached_to_field": "failed_rows_file",
					"content": failed_csv.getvalue().encode("utf-8"),
					"is_private": 1,
				}
			)
			file_doc.insert(ignore_permissions=True)

			log_doc.reload()
			log_doc.failed_rows_file = file_doc.file_url
			log_doc.status = "Partial Success" if success_row_count > 0 else "Failed"
		else:
			log_doc.reload()
			log_doc.status = "Success"

		log_doc.total_rows = total_rows
		log_doc.successful_rows = success_row_count
		log_doc.orders_created = orders_created
		log_doc.failed_rows = failed_count
		log_doc.save(ignore_permissions=True)
		frappe.db.commit()

	except Exception:
		frappe.db.rollback()
		frappe.log_error(title=f"Bulk BPO Upload Failed {log_name}", message=frappe.get_traceback())
		log_doc.db_set("status", "Failed")
		frappe.db.commit()
