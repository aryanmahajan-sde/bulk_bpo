frappe.pages['bulk-bpo-upload'].on_page_load = function (wrapper) {
	var page = frappe.ui.make_app_page({
		parent: wrapper,
		title: __('Bulk BPO Upload'),
		single_column: true,
	});

	page.add_inner_button(__('Download Template'), function () {
		window.open(frappe.urllib.get_full_url('/api/method/bulk_bpo.api.generate_template'));
	});

	page.add_inner_button(__('Download Sample'), function () {
		window.open(frappe.urllib.get_full_url('/api/method/bulk_bpo.api.generate_sample_csv'));
	});

	page.mode_field = page.add_field({
		fieldname: 'upload_mode',
		label: __('Upload Mode'),
		fieldtype: 'Select',
		options: [
			{ value: 'Create', label: __('Create New Blanket Orders') },
			{ value: 'Update', label: __('Update Existing Blanket Orders') },
		],
		default: 'Create',
		change: function () {
			update_submit_label();
			if (uploaded_file_url) {
				preview_data(uploaded_file_url);
			}
		},
	});

	let $body = $(page.body);
	let uploaded_file_url = null;
	let can_submit = false;
	let is_uploading = false;

	$body.html(`
		<style>
			.bulk-bpo-page {
				max-width: 560px;
				margin: 0 auto;
				padding: var(--padding-md) var(--padding-md) var(--padding-xl);
				min-height: calc(100vh - var(--navbar-height) - var(--page-head-height) - 80px);
				display: flex;
				flex-direction: column;
				justify-content: center;
			}
			.bulk-bpo-page.bulk-bpo-page--expanded {
				justify-content: flex-start;
				min-height: auto;
				max-width: 900px;
			}
			.bulk-bpo-intro {
				text-align: center;
				margin-bottom: var(--margin-lg);
			}
			.bulk-bpo-dropzone {
				min-height: 14rem;
				display: flex;
				flex-direction: column;
				align-items: center;
				justify-content: center;
				border: 1px dashed var(--dark-border-color);
				border-radius: var(--border-radius);
				background-color: var(--bg-color);
				cursor: pointer;
				padding: var(--padding-lg);
				text-align: center;
				transition: border-color 0.15s ease, background-color 0.15s ease;
			}
			.bulk-bpo-dropzone:hover,
			.bulk-bpo-dropzone.bulk-bpo-dropzone--active {
				border-color: var(--primary);
				background-color: var(--control-bg);
			}
			.bulk-bpo-dropzone .dropzone-icon {
				color: var(--text-muted);
				margin-bottom: var(--margin-sm);
			}
			.bulk-bpo-dropzone .dropzone-title {
				font-size: var(--text-base);
				font-weight: var(--weight-regular);
				color: var(--text-color);
				margin: 0 0 var(--margin-xs);
			}
			.bulk-bpo-dropzone .dropzone-hint {
				font-size: var(--text-sm);
				color: var(--text-muted);
				margin: 0;
			}
			.bulk-bpo-dropzone .dropzone-file {
				margin-top: var(--margin-md);
				font-size: var(--text-sm);
				font-weight: var(--weight-medium);
				color: var(--primary);
			}
			.bulk-bpo-preview-table {
				max-height: 400px;
				overflow: auto;
				border: 1px solid var(--border-color);
				border-radius: var(--border-radius);
			}
			.bulk-bpo-preview-table .table {
				margin-bottom: 0;
			}
			.bulk-bpo-preview-table thead th {
				position: sticky;
				top: 0;
				background: var(--subtle-accent);
				z-index: 1;
			}
			.bulk-bpo-row-error {
				background-color: var(--alert-bg-danger);
			}
		</style>
		<div class="bulk-bpo-page layout-main-section" id="bulk-bpo-page">
			<p class="bulk-bpo-intro text-muted">${__('Upload a spreadsheet to create or update Blanket Purchase Orders in bulk.')}</p>

			<div class="bulk-bpo-dropzone" id="bpo-upload-area">
				<div class="dropzone-icon">${frappe.utils.icon('es-line-upload', 'lg')}</div>
				<p class="dropzone-title">${__('Click or drag file here to upload')}</p>
				<p class="dropzone-hint">${__('Supports .csv, .xls, .xlsx')}</p>
				<p class="dropzone-file" id="bpo-file-name"></p>
			</div>
			<input type="file" id="bpo-file-input" accept=".csv,.xls,.xlsx" class="hidden" />

			<div id="bpo-preview-area" class="margin-top" style="display: none;">
				<div class="flex justify-between align-center margin-bottom">
					<div>
						<h6 class="margin-0">${__('Preview')} <span class="text-muted">(${__('first 50 rows')})</span></h6>
						<p class="text-muted margin-0" id="bpo-preview-summary" style="font-size: var(--text-sm);"></p>
					</div>
					<button class="btn btn-primary btn-sm" id="btn-submit-upload"></button>
				</div>
				<div id="bpo-preview-errors" class="alert alert-warning margin-bottom" style="display: none;"></div>
				<div id="bpo-preview-table-wrapper" class="bulk-bpo-preview-table"></div>
			</div>

			<div id="bpo-status-area" class="margin-top" style="display: none;">
				<div class="alert alert-info">
					<p class="margin-0">
						<strong>${__('Processing in background')}</strong><br>
						${__('Your file is being processed. Track progress in the upload log.')}
					</p>
					<div class="margin-top">
						<a href="#" id="view-log-link" class="btn btn-default btn-sm">${__('View Upload Log')}</a>
					</div>
				</div>
			</div>
		</div>
	`);

	let $page_root = $body.find('#bulk-bpo-page');
	let $upload_area = $body.find('#bpo-upload-area');
	let $file_input = $body.find('#bpo-file-input');
	let $preview_area = $body.find('#bpo-preview-area');
	let $status_area = $body.find('#bpo-status-area');
	let $submit_btn = $body.find('#btn-submit-upload');

	update_submit_label();

	function set_page_layout(expanded) {
		$page_root.toggleClass('bulk-bpo-page--expanded', expanded);
	}

	function get_mode() {
		return page.mode_field.get_value() || 'Create';
	}

	function update_submit_label() {
		let label =
			get_mode() === 'Update'
				? __('Start Bulk Update')
				: __('Start Bulk Creation');
		$submit_btn.text(label);
	}

	function set_dropzone_active(active) {
		$upload_area.toggleClass('bulk-bpo-dropzone--active', active);
	}

	$upload_area.on('click', function () {
		if (!is_uploading) {
			$file_input.click();
		}
	});

	$upload_area.on('dragover', function (e) {
		e.preventDefault();
		e.stopPropagation();
		set_dropzone_active(true);
	});

	$upload_area.on('dragleave drop', function (e) {
		e.preventDefault();
		e.stopPropagation();
		set_dropzone_active(false);
	});

	$upload_area.on('drop', function (e) {
		if (e.originalEvent.dataTransfer.files.length) {
			$file_input[0].files = e.originalEvent.dataTransfer.files;
			handle_file_upload();
		}
	});

	$file_input.on('change', handle_file_upload);

	function handle_file_upload() {
		let file = $file_input[0].files[0];
		if (!file) return;

		let ext = file.name.split('.').pop().toLowerCase();
		if (!['csv', 'xls', 'xlsx'].includes(ext)) {
			frappe.msgprint({
				title: __('Invalid File'),
				indicator: 'red',
				message: __('Please upload a .csv, .xls, or .xlsx file.'),
			});
			$file_input.val('');
			return;
		}

		$body.find('#bpo-file-name').text(file.name);
		$preview_area.hide();
		$status_area.hide();
		set_page_layout(false);
		uploaded_file_url = null;

		is_uploading = true;
		upload_file_to_server(file, function (file_doc) {
			is_uploading = false;
			uploaded_file_url = file_doc.file_url;
			preview_data(uploaded_file_url);
		});
	}

	function upload_file_to_server(file, on_success) {
		frappe.dom.freeze(__('Uploading file...'));

		let xhr = new XMLHttpRequest();
		xhr.open('POST', '/api/method/upload_file', true);
		xhr.setRequestHeader('Accept', 'application/json');
		xhr.setRequestHeader('X-Frappe-CSRF-Token', frappe.csrf_token);

		let form_data = new FormData();
		form_data.append('file', file, file.name);
		form_data.append('is_private', 1);
		form_data.append('folder', 'Home');

		xhr.onload = function () {
			frappe.dom.unfreeze();
			if (xhr.status === 200) {
				let r = JSON.parse(xhr.responseText);
				if (r.message && r.message.doctype === 'File') {
					on_success(r.message);
					return;
				}
			}
			frappe.msgprint({
				title: __('Upload Failed'),
				indicator: 'red',
				message: __('Could not upload the file. Please try again.'),
			});
			$file_input.val('');
			$body.find('#bpo-file-name').text('');
		};

		xhr.onerror = function () {
			frappe.dom.unfreeze();
			is_uploading = false;
			frappe.msgprint({
				title: __('Upload Failed'),
				indicator: 'red',
				message: __('Could not upload the file. Please try again.'),
			});
		};

		xhr.send(form_data);
	}

	function preview_data(file_url) {
		frappe.call({
			method: 'bulk_bpo.api.validate_and_preview',
			args: { file_url: file_url, mode: get_mode() },
			freeze: true,
			freeze_message: __('Validating file...'),
			callback: function (r) {
				if (r.message && r.message.status === 'success') {
					can_submit = !!r.message.can_submit;
					render_preview_table(r.message.preview_data, r.message);
					$preview_area.show();
					set_page_layout(true);
				} else {
					frappe.msgprint({
						title: __('Validation Error'),
						indicator: 'red',
						message:
							r.message?.message ||
							__('An error occurred while parsing the file'),
					});
					$file_input.val('');
					$body.find('#bpo-file-name').text('');
				}
			},
		});
	}

	function escape_cell(val) {
		return frappe.utils.escape_html(String(val ?? ''));
	}

	function render_preview_table(data, meta) {
		let $summary = $body.find('#bpo-preview-summary');
		let $errors = $body.find('#bpo-preview-errors');

		if (meta) {
			$summary.text(
				__('Total rows: {0}', [meta.total_rows]) +
					(meta.error_count
						? ' · ' + __('Errors: {0}', [meta.error_count])
						: ' · ' + __('All rows valid'))
			);
		}

		if (!can_submit) {
			$errors
				.show()
				.text(
					meta?.error_count
						? __('Fix all validation errors in the file before submitting.')
						: __('No valid rows to submit.')
				);
			$submit_btn.prop('disabled', true);
		} else {
			$errors.hide();
			$submit_btn.prop('disabled', false);
		}

		if (!data || !data.length) {
			$body
				.find('#bpo-preview-table-wrapper')
				.html(`<p class="text-muted text-center padding">${__('No data found in file.')}</p>`);
			$submit_btn.hide();
			return;
		}

		let columns = Object.keys(data[0]).filter((k) => k !== '_errors');
		columns.push('_errors');

		let html = '<table class="table table-bordered">';
		html += '<thead><tr>';
		columns.forEach((col) => {
			let label = col === '_errors' ? __('Errors') : col;
			html += `<th>${escape_cell(label)}</th>`;
		});
		html += '</tr></thead><tbody>';

		data.forEach((row) => {
			let row_class = row._errors ? 'bulk-bpo-row-error' : '';
			html += `<tr class="${row_class}">`;
			columns.forEach((col) => {
				let val = row[col] || '';
				if (col === '_errors' && val) {
					html += `<td class="text-danger">${escape_cell(val)}</td>`;
				} else {
					html += `<td>${escape_cell(val)}</td>`;
				}
			});
			html += '</tr>';
		});
		html += '</tbody></table>';

		$body.find('#bpo-preview-table-wrapper').html(html);
		$submit_btn.show();
	}

	$submit_btn.on('click', function () {
		if (!uploaded_file_url || !can_submit) {
			frappe.msgprint({
				title: __('Cannot Submit'),
				indicator: 'orange',
				message: __('Resolve all row errors before starting the bulk upload.'),
			});
			return;
		}

		let confirm_msg =
			get_mode() === 'Update'
				? __('Are you sure you want to update blanket orders from this file?')
				: __('Are you sure you want to create blanket orders from this file?');

		frappe.confirm(confirm_msg, function () {
			frappe.call({
				method: 'bulk_bpo.api.initiate_upload',
				args: { file_url: uploaded_file_url, mode: get_mode() },
				freeze: true,
				freeze_message: __('Starting bulk upload...'),
				callback: function (r) {
					if (r.message) {
						let log_name = r.message;
						$preview_area.hide();
						$status_area.show();
						set_page_layout(true);
						$body
							.find('#view-log-link')
							.attr('href', '/app/bulk-bpo-upload-log/' + log_name);
						frappe.show_alert({
							message: __('Upload process initiated in background.'),
							indicator: 'green',
						});
					}
				},
			});
		});
	});
};
