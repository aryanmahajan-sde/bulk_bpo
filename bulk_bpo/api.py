import frappe
import csv
import io
import json
import pandas as pd
from frappe import _

@frappe.whitelist()
def generate_template():
    """Generates a CSV template for Bulk BPO Upload."""
    
    columns = [
        "Blanket Order ID",
        "Supplier",
        "Company",
        "Item Code",
        "Item Name",
        "Quantity",
        "Rate",
        "UOM",
        "From Date",
        "To Date",
        "Warehouse",
        "Currency",
        "Notes"
    ]
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(columns)
    
    csv_data = output.getvalue()
    
    frappe.response['result'] = csv_data
    frappe.response['type'] = 'csv'
    frappe.response['doctype'] = 'Bulk BPO Upload'
    frappe.local.response.filename = "Bulk_BPO_Upload_Template.csv"

def robust_read_csv(file_path):
    """Reads a CSV file robustly, handling jagged rows and multiple encodings."""
    encodings = ['utf-8', 'latin-1', 'cp1252']
    data = []
    
    for enc in encodings:
        try:
            with open(file_path, 'r', encoding=enc) as f:
                reader = csv.reader(f)
                data = list(reader)
            break
        except UnicodeDecodeError:
            continue
            
    if not data:
        raise Exception("Could not read CSV file with standard encodings.")
        
    if data:
        max_cols = max(len(row) for row in data)
        padded_data = [row + [''] * (max_cols - len(row)) for row in data]
        return pd.DataFrame(padded_data)
    return pd.DataFrame()

@frappe.whitelist()
def validate_and_preview(file_url):
    """Parses and validates CSV. Returns top 50 rows for preview with error status."""
    try:
        file_doc = frappe.get_doc("File", {"file_url": file_url})
        file_path = file_doc.get_full_path()
        
        try:
            if file_path.endswith('.xlsx') or file_path.endswith('.xls'):
                df = pd.read_excel(file_path)
            else:
                df = robust_read_csv(file_path)
        except Exception as e:
            frappe.log_error(title="CSV Parse Error", message=frappe.get_traceback())
            return {"status": "error", "message": f"Invalid format: {str(e)}"}
            
        required_cols = ["Supplier", "Company", "Item Code", "Quantity", "Rate", "UOM", "From Date", "To Date"]
        required_cols_lower = [c.lower() for c in required_cols]
        
        # Try to find header if there's a title row above it
        current_cols_lower = [str(c).strip().lower() for c in df.columns]
        if not all(c in current_cols_lower for c in required_cols_lower):
            for i in range(min(10, len(df))):
                row_values = [str(x).strip().lower() for x in df.iloc[i].values]
                if all(c in row_values for c in required_cols_lower):
                    df.columns = [str(x).strip() for x in df.iloc[i].values]
                    df = df.iloc[i+1:].reset_index(drop=True)
                    break

        # Check again after trying to find the header
        current_cols_lower = [str(c).strip().lower() for c in df.columns]
        missing_cols = [c for c in required_cols if c.lower() not in current_cols_lower]
        
        if missing_cols:
            return {"status": "error", "message": _("Missing columns: {0}. Found columns: {1}").format(", ".join(missing_cols), ", ".join([str(c) for c in df.columns]))}
            
        preview_data = []
        errors = []
        
        for idx, row in df.head(50).iterrows():
            row_errors = []
            
            # Basic validation for preview
            if not pd.isna(row.get('Supplier')) and not frappe.db.exists('Supplier', str(row.get('Supplier')).strip()):
                row_errors.append(f"Supplier {row.get('Supplier')} not found")
                
            if not pd.isna(row.get('Item Code')) and not frappe.db.exists('Item', str(row.get('Item Code')).strip()):
                row_errors.append(f"Item {row.get('Item Code')} not found")
                
            try:
                qty = float(row.get('Quantity', 0))
                if qty <= 0:
                    row_errors.append("Quantity must be > 0")
            except:
                row_errors.append("Invalid Quantity")
                
            row_data = row.fillna('').to_dict()
            row_data['_errors'] = ", ".join(row_errors)
            
            preview_data.append(row_data)
            
        return {
            "status": "success",
            "total_rows": len(df),
            "preview_data": preview_data
        }
    except Exception as e:
        frappe.log_error(title="Bulk BPO Preview Error", message=frappe.get_traceback())
        return {"status": "error", "message": str(e)}

@frappe.whitelist()
def initiate_upload(file_url, mode):
    """Creates a tracking log and enqueues the background job."""
    log_doc = frappe.get_doc({
        "doctype": "Bulk BPO Upload Log",
        "upload_file": file_url,
        "mode": mode,
        "status": "Pending"
    })
    log_doc.insert(ignore_permissions=True)
    frappe.db.commit()
    
    frappe.enqueue(
        "bulk_bpo.api.process_bulk_upload",
        queue="long",
        timeout=3600,
        log_name=log_doc.name,
        file_url=file_url,
        mode=mode
    )
    
    return log_doc.name

def process_bulk_upload(log_name, file_url, mode):
    """Background job to process the uploaded file."""
    log_doc = frappe.get_doc("Bulk BPO Upload Log", log_name)
    try:
        log_doc.db_set("status", "In Progress")
        
        file_doc = frappe.get_doc("File", {"file_url": file_url})
        file_path = file_doc.get_full_path()
        if file_path.endswith('.xlsx') or file_path.endswith('.xls'):
            df = pd.read_excel(file_path)
        else:
            df = robust_read_csv(file_path)
            
        required_cols = ["Supplier", "Company", "Item Code", "Quantity", "Rate", "UOM", "From Date", "To Date"]
        required_cols_lower = [c.lower() for c in required_cols]
        
        current_cols_lower = [str(c).strip().lower() for c in df.columns]
        if not all(c in current_cols_lower for c in required_cols_lower):
            for i in range(min(10, len(df))):
                row_values = [str(x).strip().lower() for x in df.iloc[i].values]
                if all(c in row_values for c in required_cols_lower):
                    df.columns = [str(x).strip() for x in df.iloc[i].values]
                    df = df.iloc[i+1:].reset_index(drop=True)
                    break
        
        total_rows = len(df)
        success_count = 0
        failed_count = 0
        failed_rows = []
        
        # Fill NaNs so groupby doesn't drop rows with empty values
        df['Currency'] = df.get('Currency', pd.Series(['']*len(df))).fillna('')
        df['From Date'] = df.get('From Date', pd.Series(['']*len(df))).fillna('')
        df['To Date'] = df.get('To Date', pd.Series(['']*len(df))).fillna('')
        
        # Group by Supplier, Company, Currency, From Date, To Date
        groups = df.groupby(['Supplier', 'Company', 'Currency', 'From Date', 'To Date'])
        
        for (supplier, company, currency, from_date, to_date), group in groups:
            group_failed = []
            valid_items = []
            
            for idx, row in group.iterrows():
                row_err = validate_row(row)
                if row_err:
                    failed_rows.append({"row": row.to_dict(), "error": row_err})
                    failed_count += 1
                else:
                    valid_items.append(row)
                    
            if not valid_items:
                continue
                
            try:
                if mode == "Create":
                    # Prevent duplicates
                    existing = frappe.db.exists("Blanket Order", {
                        "supplier": supplier,
                        "company": company,
                        "from_date": from_date,
                        "to_date": to_date,
                        "docstatus": ["<", 2]
                    })
                    if existing:
                        raise Exception(f"An active Blanket Order already exists for Supplier '{supplier}' in this date range.")
                        
                    bpo = frappe.new_doc("Blanket Order")
                    bpo.supplier = supplier
                    bpo.company = company
                    bpo.blanket_order_type = "Purchasing"
                    bpo.from_date = from_date
                    bpo.to_date = to_date
                    # currency is typically on child tables or default but standard Blanket Order might not have Currency at parent level. Let's check Blanket Order fields.
                    # Standard Blanket Order has Supplier, Company, Blanket Order Type. 
                    
                    for item_row in valid_items:
                        bpo.append("items", {
                            "item_code": item_row['Item Code'],
                            "qty": item_row['Quantity'],
                            "rate": item_row['Rate'],
                            "uom": item_row['UOM']
                        })
                    
                    bpo.insert(ignore_permissions=True)
                    bpo.submit()
                    success_count += len(valid_items)
                    frappe.db.commit()
                else:
                    # Update mode
                    bpo_id = valid_items[0].get('Blanket Order ID')
                    if bpo_id and not pd.isna(bpo_id) and frappe.db.exists("Blanket Order", bpo_id):
                        bpo = frappe.get_doc("Blanket Order", bpo_id)
                        if bpo.docstatus == 1: # Submitted
                            # Cancel and amend or throw error. For now, throw error
                            raise Exception(f"Cannot update submitted Blanket Order {bpo_id}")
                        else:
                            bpo.items = [] # clear existing items? Or append? The requirement doesn't specify. Assuming overwrite or append. Let's append.
                            for item_row in valid_items:
                                bpo.append("items", {
                                    "item_code": item_row['Item Code'],
                                    "qty": item_row['Quantity'],
                                    "rate": item_row['Rate'],
                                    "uom": item_row['UOM']
                                })
                            bpo.save(ignore_permissions=True)
                            success_count += len(valid_items)
                            frappe.db.commit()
                    else:
                        raise Exception("Blanket Order ID missing or invalid for Update Mode")
            except Exception as e:
                frappe.db.rollback()
                for item_row in valid_items:
                    failed_rows.append({"row": item_row.to_dict(), "error": str(e)})
                    failed_count += 1
                    
        if failed_rows:
            # generate failed rows file
            failed_csv = io.StringIO()
            writer = csv.writer(failed_csv)
            cols = list(df.columns) + ["Error Reason"]
            writer.writerow(cols)
            for f in failed_rows:
                r = f['row']
                row_data = [r.get(c, '') for c in df.columns] + [f['error']]
                writer.writerow(row_data)
                
            file_doc = frappe.get_doc({
                "doctype": "File",
                "file_name": f"failed_rows_{log_name}.csv",
                "attached_to_doctype": "Bulk BPO Upload Log",
                "attached_to_name": log_name,
                "attached_to_field": "failed_rows_file",
                "content": failed_csv.getvalue().encode('utf-8')
            })
            file_doc.insert(ignore_permissions=True)
            
            log_doc.reload()
            log_doc.failed_rows_file = file_doc.file_url
            log_doc.status = "Partial Success" if success_count > 0 else "Failed"
        else:
            log_doc.reload()
            log_doc.status = "Success"
            
        log_doc.total_rows = total_rows
        log_doc.successful_rows = success_count
        log_doc.failed_rows = failed_count
            
        log_doc.save(ignore_permissions=True)
        frappe.db.commit()
        
    except Exception as e:
        frappe.db.rollback()
        frappe.log_error(title=f"Bulk BPO Upload Failed {log_name}", message=frappe.get_traceback())
        log_doc.db_set("status", "Failed")
        frappe.db.commit()

def validate_row(row):
    """Validates a single row and returns error message if any."""
    errors = []
    
    supplier = str(row.get('Supplier', '')).strip()
    item_code = str(row.get('Item Code', '')).strip()
    
    if not supplier or not frappe.db.exists('Supplier', supplier):
        errors.append("Invalid Supplier")
    if not item_code or not frappe.db.exists('Item', item_code):
        errors.append("Invalid Item Code")
        
    try:
        qty = float(row.get('Quantity', 0))
        if qty <= 0:
            errors.append("Qty <= 0")
    except:
        errors.append("Invalid Qty")
        
    try:
        rate = float(row.get('Rate', 0))
        if rate < 0:
            errors.append("Rate < 0")
    except:
        errors.append("Invalid Rate")
        
    from_date = row.get('From Date')
    to_date = row.get('To Date')
    if pd.isna(from_date) or pd.isna(to_date):
        errors.append("Missing dates")
    else:
        # basic comparison
        if from_date > to_date:
            errors.append("From > To Date")
            
    if errors:
        return " | ".join(errors)
    return None
