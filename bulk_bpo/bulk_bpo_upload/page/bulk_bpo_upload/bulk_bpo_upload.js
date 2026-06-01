frappe.pages['bulk-bpo-upload'].on_page_load = function (wrapper) {
    var page = frappe.ui.make_app_page({
        parent: wrapper,
        title: 'Bulk BPO Upload',
        single_column: true
    });

    page.add_inner_button(__('Download Template'), function () {
        window.open(frappe.urllib.get_full_url('/api/method/bulk_bpo.api.generate_template'));
    });

    let $body = $(page.body);
    let uploaded_file_url = null;
    let mode = 'Create'; // default

    // Build UI
    $body.html(`
        <style>
            .bpo-upload-area-hover {
                background-color: var(--control-bg-hover, #f1f5f9) !important;
                border-color: var(--primary-color, #2490ef) !important;
            }
            .bpo-card {
                transition: box-shadow 0.2s ease;
            }
            .bpo-card:hover {
                box-shadow: 0 8px 24px rgba(0,0,0,0.08) !important;
            }
        </style>
        <div class="bpo-upload-wrapper" style="max-width: 900px; margin: 20px auto; font-family: var(--font-stack);">
            <div class="bpo-card" style="padding: 30px; border-radius: 12px; box-shadow: 0 4px 12px rgba(0,0,0,0.05); background: var(--card-bg, #fff); border: 1px solid var(--border-color, #e2e8f0);">
                
                <h3 style="margin-top: 0; font-weight: 600; margin-bottom: 25px; color: var(--text-color, #1a202c);">
                    Upload Blanket Orders
                </h3>

                <div class="row">
                    <div class="col-sm-12">
                        <div class="form-group">
                            <label style="font-weight: 500; font-size: 13px; color: var(--text-muted, #64748b);">Upload Mode</label>
                            <select class="form-control" id="bpo-mode" style="border-radius: 6px; box-shadow: none; border-color: var(--border-color, #e2e8f0); height: 38px; appearance: none; -webkit-appearance: none; -moz-appearance: none; background-image: url('data:image/svg+xml;utf8,<svg fill=%22none%22 stroke=%22%2364748b%22 stroke-width=%222%22 stroke-linecap=%22round%22 stroke-linejoin=%22round%22 viewBox=%220 0 24 24%22 xmlns=%22http://www.w3.org/2000/svg%22><polyline points=%226 9 12 15 18 9%22/></svg>'); background-repeat: no-repeat; background-position: right 12px center; background-size: 16px; padding-right: 40px; background-color: var(--card-bg, #fff); cursor: pointer;">
                                <option value="Create">Create New Blanket Orders</option>
                                <option value="Update">Update Existing Blanket Orders</option>
                            </select>
                        </div>
                    </div>
                    <div class="col-sm-12" style="margin-top: 20px;">
                        <div id="bpo-upload-area" style="border: 2px dashed var(--border-color, #cbd5e1); padding: 50px 20px; text-align: center; cursor: pointer; border-radius: 10px; background-color: var(--control-bg, #f8fafc); transition: all 0.2s ease;">
                            <div style="font-size: 40px; color: var(--text-muted, #94a3b8); margin-bottom: 10px;">
                                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
                                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path>
                                    <polyline points="17 8 12 3 7 8"></polyline>
                                    <line x1="12" y1="3" x2="12" y2="15"></line>
                                </svg>
                            </div>
                            <h4 style="font-weight: 500; color: var(--text-color, #334155); margin-bottom: 5px;">Click or drag file here to upload</h4>
                            <p class="text-muted" style="font-size: 13px; margin: 0;">Supports .csv, .xls, .xlsx</p>
                            <p id="bpo-file-name" style="font-weight: 600; color: var(--primary-color, #2490ef); margin-top: 15px; font-size: 14px;"></p>
                        </div>
                        <input type="file" id="bpo-file-input" accept=".csv, .xls, .xlsx" style="display: none;" />
                    </div>
                </div>

                <div id="bpo-preview-area" style="margin-top: 30px; display: none;">
                    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 15px;">
                        <h4 style="font-weight: 600; color: var(--text-color, #1a202c); margin: 0;">Preview (Top 50 rows)</h4>
                        <button class="btn btn-primary btn-sm" id="btn-submit-upload" style="border-radius: 6px; padding: 6px 16px; font-weight: 500; box-shadow: 0 2px 4px rgba(36, 144, 239, 0.2);">
                            Start Bulk Creation
                        </button>
                    </div>
                    <div id="bpo-preview-table-wrapper" style="overflow-x: auto; max-height: 400px; border: 1px solid var(--border-color, #e2e8f0); border-radius: 8px;"></div>
                </div>

                <div id="bpo-status-area" style="margin-top: 30px; display: none;">
                    <div class="alert" style="background-color: var(--blue-50, #eff6ff); border: 1px solid var(--blue-200, #bfdbfe); color: var(--blue-800, #1e40af); border-radius: 8px;">
                        <h4 style="font-weight: 600; margin-top: 0;">
                            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="margin-bottom: -4px; margin-right: 5px;">
                                <circle cx="12" cy="12" r="10"></circle>
                                <polyline points="12 6 12 12 16 14"></polyline>
                            </svg>
                            Upload in Progress
                        </h4>
                        <p style="margin-bottom: 15px;">Your file is being processed in the background. You can track the status here.</p>
                        <div class="progress" style="height: 10px; border-radius: 5px; background-color: var(--blue-200, #bfdbfe);">
                            <div class="progress-bar progress-bar-striped active" style="width: 100%; background-color: var(--blue-600, #2563eb);"></div>
                        </div>
                        <div style="margin-top: 15px;">
                            <a href="#" id="view-log-link" class="btn btn-default btn-sm" style="border-radius: 6px;">
                                View Upload Log
                            </a>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `);

    let $upload_area = $body.find('#bpo-upload-area');
    let $file_input = $body.find('#bpo-file-input');
    let $mode_select = $body.find('#bpo-mode');
    let $preview_area = $body.find('#bpo-preview-area');
    let $status_area = $body.find('#bpo-status-area');
    let $submit_btn = $body.find('#btn-submit-upload');

    $mode_select.on('change', function () {
        mode = $(this).val();
    });

    $upload_area.on('click', function () {
        $file_input.click();
    });

    $upload_area.on('dragover', function (e) {
        e.preventDefault();
        e.stopPropagation();
        $(this).addClass('bpo-upload-area-hover');
    });

    $upload_area.on('dragleave', function (e) {
        e.preventDefault();
        e.stopPropagation();
        $(this).removeClass('bpo-upload-area-hover');
    });

    $upload_area.on('drop', function (e) {
        e.preventDefault();
        e.stopPropagation();
        $(this).removeClass('bpo-upload-area-hover');
        if (e.originalEvent.dataTransfer.files.length) {
            $file_input[0].files = e.originalEvent.dataTransfer.files;
            handle_file_upload();
        }
    });

    $file_input.on('change', handle_file_upload);

    function handle_file_upload() {
        let file = $file_input[0].files[0];
        if (!file) return;

        $body.find('#bpo-file-name').html(`
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="margin-bottom: -3px; margin-right: 4px;">
                <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path>
                <polyline points="14 2 14 8 20 8"></polyline>
            </svg>
            ${file.name}
        `);
        $preview_area.hide();
        $status_area.hide();

        let uploader = new frappe.ui.FileUploader({
            files: [file],
            folder: 'Home',
            on_success: function (file_doc) {
                uploaded_file_url = file_doc.file_url;
                preview_data(uploaded_file_url);
            }
        });
    }

    function preview_data(file_url) {
        frappe.call({
            method: 'bulk_bpo.api.validate_and_preview',
            args: { file_url: file_url },
            freeze: true,
            freeze_message: __('Validating File...'),
            callback: function (r) {
                if (r.message && r.message.status === 'success') {
                    render_preview_table(r.message.preview_data);
                    $preview_area.show();
                } else {
                    frappe.msgprint({
                        title: __('Validation Error'),
                        indicator: 'red',
                        message: r.message ? r.message.message : __('An error occurred while parsing the file')
                    });
                }
            }
        });
    }

    function render_preview_table(data) {
        if (!data || !data.length) {
            $body.find('#bpo-preview-table-wrapper').html('<p class="p-4 text-muted text-center" style="margin:0;">No data found in file.</p>');
            $submit_btn.hide();
            return;
        }

        let columns = Object.keys(data[0]).filter(k => k !== '_errors');
        columns.push('_errors');

        let html = '<table style="margin: 0; font-size: 13px; width: 100%; border-collapse: collapse; text-align: left;">';
        html += '<thead style="background-color: var(--gray-50, #f8fafc); position: sticky; top: 0; z-index: 1; box-shadow: 0 1px 0 var(--border-color, #e2e8f0);"><tr>';
        columns.forEach(col => {
            html += `<th style="padding: 12px 16px; font-weight: 600; color: var(--text-muted, #64748b); border-bottom: 1px solid var(--border-color, #e2e8f0); white-space: nowrap;">${col}</th>`;
        });
        html += '</tr></thead><tbody>';

        data.forEach(row => {
            let rowStyle = row._errors ? 'background-color: var(--red-50, #fef2f2);' : 'background-color: var(--card-bg, #fff); transition: background-color 0.15s ease;';
            let hoverClass = row._errors ? '' : 'onmouseover="this.style.backgroundColor=\'var(--control-bg-hover, #f1f5f9)\'" onmouseout="this.style.backgroundColor=\'var(--card-bg, #fff)\'"';
            html += `<tr style="${rowStyle}" ${hoverClass}>`;
            columns.forEach(col => {
                let val = row[col] || '';
                if (col === '_errors' && val) {
                    html += `<td style="padding: 12px 16px; border-bottom: 1px solid var(--border-color, #e2e8f0); color: var(--red-600, #dc2626); font-weight: 500;">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="margin-bottom: -2px; margin-right: 4px;">
                            <circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line>
                        </svg>
                        ${val}
                    </td>`;
                } else {
                    html += `<td style="padding: 12px 16px; border-bottom: 1px solid var(--border-color, #e2e8f0); color: var(--text-color, #334155); white-space: nowrap;">${val}</td>`;
                }
            });
            html += '</tr>';
        });
        html += '</tbody></table>';

        $body.find('#bpo-preview-table-wrapper').html(html);
        $submit_btn.show();
    }

    $submit_btn.on('click', function () {
        if (!uploaded_file_url) return;

        frappe.confirm(__('Are you sure you want to process this file in bulk?'), function () {
            frappe.call({
                method: 'bulk_bpo.api.initiate_upload',
                args: { file_url: uploaded_file_url, mode: mode },
                freeze: true,
                callback: function (r) {
                    if (r.message) {
                        let log_name = r.message;
                        $preview_area.hide();
                        $status_area.show();
                        $body.find('#view-log-link').attr('href', '/app/bulk-bpo-upload-log/' + log_name);
                        frappe.show_alert({ message: __('Upload process initiated in background.'), indicator: 'green' });
                    }
                }
            });
        });
    });
}