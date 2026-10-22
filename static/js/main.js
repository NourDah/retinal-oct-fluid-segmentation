/* Dashboard + reports front-end logic.
 *
 * Talks to the same JSON API documented at /docs, so anything the UI does
 * can also be scripted directly against the endpoints.
 */
const OCT = (() => {
  'use strict';

  const JOB_POLL_MS = 2000;

  async function api(path, options = {}) {
    const res = await fetch(path, {
      headers: { 'Content-Type': 'application/json' },
      ...options,
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(body.detail || `Request failed (${res.status})`);
    }
    return res.json();
  }

  function toast(message, variant = 'danger') {
    const el = document.createElement('div');
    el.className = `alert alert-${variant} alert-dismissible fade show position-fixed shadow`;
    el.style.cssText = 'top:1rem;right:1rem;z-index:1080;max-width:420px';
    el.innerHTML = `${message}<button type="button" class="btn-close" data-bs-dismiss="alert"></button>`;
    document.body.appendChild(el);
    setTimeout(() => el.remove(), 6000);
  }

  /* ---------- compute configuration panel ---------- */

  function renderSettings(s) {
    const set = (id, value) => {
      const el = document.getElementById(id);
      if (el) el.textContent = value;
    };
    set('stat-vram', s.gpu_vram_gb === null ? 'None (CPU)' : `${s.gpu_vram_gb} GB`);
    set('stat-source', s.detection_source);
    set('stat-mode', s.compute_mode);
    set('stat-device', s.device);
    set('stat-encoder', s.encoder_name);
    set('stat-channels', s.channels);
    set('stat-batch', `${s.batch_size} × ${s.accum_steps}`);
    set('stat-imgsize', s.img_size);
    set('nav-mode', s.compute_mode);
    set('nav-encoder', s.encoder_name);
    set('nav-device', s.device.toUpperCase());

    const warn = document.getElementById('encoder-warning');
    const warnText = document.getElementById('encoder-warning-text');
    if (warn && warnText) {
      warnText.textContent = s.encoder_warning || '';
      warn.classList.toggle('d-none', !s.encoder_warning);
    }

    document.querySelectorAll('.btn-encoder').forEach((b) =>
      b.classList.toggle('active', b.dataset.encoder === s.encoder_name));
    document.querySelectorAll('.btn-mode').forEach((b) =>
      b.classList.toggle('active', b.dataset.mode === s.compute_mode));
  }

  async function applyOverride(payload) {
    try {
      renderSettings(await api('/api/gpu-info/override', {
        method: 'POST',
        body: JSON.stringify(payload),
      }));
    } catch (err) {
      toast(`Could not apply override: ${err.message}`);
    }
  }

  function initDevicePanel() {
    document.querySelectorAll('.btn-encoder').forEach((btn) =>
      btn.addEventListener('click', () => applyOverride({ encoder_name: btn.dataset.encoder })));
    document.querySelectorAll('.btn-mode').forEach((btn) =>
      btn.addEventListener('click', () => applyOverride({ compute_mode: btn.dataset.mode })));

    const reset = document.getElementById('btn-reset-config');
    if (reset) reset.addEventListener('click', () => applyOverride({ reset: true }));

    api('/api/gpu-info').then(renderSettings).catch(() => { /* keep server-rendered values */ });
  }

  /* ---------- uploads ---------- */

  function initUpload() {
    const form = document.getElementById('upload-form');
    if (!form) return;

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const files = document.getElementById('upload-files').files;
      if (!files.length) return;

      const data = new FormData();
      Array.from(files).forEach((f) => data.append('files', f));
      const name = document.getElementById('upload-name').value.trim();
      if (name) data.append('display_name', name);

      const progress = document.getElementById('upload-progress');
      const submit = document.getElementById('upload-submit');
      progress.classList.remove('d-none');
      submit.disabled = true;

      try {
        // No JSON Content-Type here: the browser must set the multipart boundary.
        const res = await fetch('/upload', { method: 'POST', body: data });
        const body = await res.json();
        if (!res.ok) throw new Error(body.detail || 'Upload failed');
        toast(`Uploaded "${body.display_name}" (${body.num_slices} slices)`, 'success');
        form.reset();
        refreshUploads();
      } catch (err) {
        toast(`Upload failed: ${err.message}`);
      } finally {
        progress.classList.add('d-none');
        submit.disabled = false;
      }
    });
  }

  async function refreshUploads() {
    const tbody = document.getElementById('uploads-tbody');
    if (!tbody) return;
    try {
      const { uploads } = await api('/api/uploads');
      document.getElementById('uploads-count').textContent = uploads.length;

      if (!uploads.length) {
        tbody.innerHTML = `<tr><td colspan="5" class="text-center text-muted py-4">
          No volumes yet. Upload one above, or generate demo data with
          <code>python scripts/generate_demo_data.py</code>.</td></tr>`;
        return;
      }

      tbody.innerHTML = uploads.map((u) => `
        <tr>
          <td class="text-truncate" style="max-width:200px" title="${u.volume_id}">${escapeHtml(u.display_name)}</td>
          <td>${u.num_slices}</td>
          <td class="small text-muted">${u.width}×${u.height}</td>
          <td class="small text-muted">${u.uploaded_at.slice(0, 16).replace('T', ' ')}</td>
          <td class="text-end">
            <a class="btn btn-sm btn-outline-primary" href="/reports?volume=${u.volume_id}" title="Run inference">
              <i class="bi bi-play"></i></a>
            <button class="btn btn-sm btn-outline-danger btn-delete-upload" data-volume-id="${u.volume_id}"
                    title="Delete"><i class="bi bi-trash"></i></button>
          </td>
        </tr>`).join('');

      bindDeleteButtons();
    } catch (err) {
      console.error(err);
    }
  }

  function bindDeleteButtons() {
    document.querySelectorAll('.btn-delete-upload').forEach((btn) => {
      btn.addEventListener('click', async () => {
        if (!confirm('Delete this volume and all of its files?')) return;
        try {
          await api(`/api/uploads/${btn.dataset.volumeId}`, { method: 'DELETE' });
          refreshUploads();
        } catch (err) {
          toast(`Delete failed: ${err.message}`);
        }
      });
    });
  }

  /* ---------- training ---------- */

  function initTraining() {
    const form = document.getElementById('train-form');
    if (!form) return;

    // Report what the chosen dataset's masks actually contain, and preselect
    // the head width they call for. The operator can still override it; the
    // point is that the default now comes from the data rather than from a
    // config value that has nothing to do with the dataset in the box.
    const rootInput = document.getElementById('train-data-root');
    const info = document.getElementById('train-data-info');
    const headSelect = document.getElementById('train-num-classes');
    let headTouched = false;
    if (headSelect) headSelect.addEventListener('change', () => { headTouched = true; });

    if (rootInput && info) {
      let timer = null;
      const inspect = async () => {
        const root = rootInput.value.trim();
        try {
          const q = root ? `?data_root=${encodeURIComponent(root)}` : '';
          const d = await api(`/api/dataset-info${q}`);
          if (!d.masks_read) {
            info.innerHTML = '<span class="text-warning">No masks found in this folder.</span>';
            return;
          }
          const sampled = d.complete ? 'all' : `first ${d.masks_read}`;
          info.innerHTML = `Masks contain classes [${d.labels.join(', ')}] `
            + `&mdash; needs a <strong>${d.recommended_num_classes}-class</strong> head `
            + `<span class="text-muted">(${sampled} masks read)</span>`;
          if (headSelect && !headTouched) {
            const match = [...headSelect.options]
              .find((o) => parseInt(o.value, 10) === d.recommended_num_classes);
            if (match) headSelect.value = match.value;
          }
        } catch (err) {
          info.innerHTML = `<span class="text-danger">${err.message}</span>`;
        }
      };
      rootInput.addEventListener('input', () => {
        clearTimeout(timer);
        timer = setTimeout(inspect, 400);
      });
      inspect();
    }

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const payload = {
        model_name: document.getElementById('train-model-name').value.trim(),
        epochs: parseInt(document.getElementById('train-epochs').value, 10),
        data_root: document.getElementById('train-data-root').value.trim() || null,
        compute_mode: document.getElementById('train-mode').value || null,
        encoder_name: document.getElementById('train-encoder').value || null,
        batch_size: parseInt(document.getElementById('train-batch').value, 10) || null,
        // Was omitted entirely, so every run fell back to the app config's head
        // width whatever the dataset held. The server rejects a head too narrow
        // for the masks and warns when one is wider than the data needs.
        num_classes: parseInt(document.getElementById('train-num-classes').value, 10) || null,
      };
      try {
        const job = await api('/train', { method: 'POST', body: JSON.stringify(payload) });
        toast(`Training started (${job.compute_mode} / ${job.encoder_name})`, 'success');
        refreshJobs();
      } catch (err) {
        toast(`Could not start training: ${err.message}`);
      }
    });
  }

  const STATUS_BADGE = {
    queued: 'secondary', running: 'primary', completed: 'success', failed: 'danger',
  };

  async function refreshJobs() {
    const tbody = document.getElementById('jobs-tbody');
    if (!tbody) return;
    try {
      const { jobs } = await api('/api/jobs');
      if (!jobs.length) {
        tbody.innerHTML = `<tr><td colspan="6" class="text-center text-muted py-4">
          No training jobs yet.</td></tr>`;
        return;
      }
      tbody.innerHTML = jobs.map((j) => {
        const pct = j.total_epochs ? Math.round((j.epoch / j.total_epochs) * 100) : 0;
        return `
        <tr>
          <td class="small">${escapeHtml(j.model_name)}${j.version ? ` <span class="text-muted">${j.version}</span>` : ''}</td>
          <td class="small text-muted">${j.compute_mode} / ${j.encoder_name}</td>
          <td style="min-width:110px">
            <div class="progress" style="height:14px">
              <div class="progress-bar ${j.status === 'running' ? 'progress-bar-striped progress-bar-animated' : ''}"
                   style="width:${pct}%">${j.epoch}/${j.total_epochs}</div>
            </div>
          </td>
          <td class="small">${j.loss ?? '–'}</td>
          <td class="small">${fmtDice(j.dice)}</td>
          <td><span class="badge bg-${STATUS_BADGE[j.status] || 'secondary'}"
                    title="${escapeHtml(j.message)}">${j.status}</span></td>
        </tr>`;
      }).join('');

      // Refresh the model table whenever a job finishes, so new versions appear.
      if (jobs.some((j) => j.status === 'completed')) refreshModels();
    } catch (err) {
      console.error(err);
    }
  }

  /* ---------- models ---------- */

  async function refreshModels() {
    const tbody = document.getElementById('models-tbody');
    if (!tbody) return;
    try {
      const { models } = await api('/model/status');
      const rows = [];
      Object.entries(models).forEach(([name, info]) => {
        info.versions.forEach((v) => {
          rows.push(`
            <tr>
              <td class="small fw-semibold">${escapeHtml(name)}</td>
              <td class="small">${v.version}</td>
              <td class="small text-muted">${v.compute_mode}</td>
              <td class="small text-muted">${v.encoder_name}</td>
              <td class="small">${v.epoch}</td>
              <td class="small">${fmtDice(v.val_dice)}</td>
              <td class="small text-muted nowrap">${v.size_mb} MB</td>
              <td>${v.promoted
                ? '<span class="badge bg-success">promoted</span>'
                : '<span class="badge bg-light text-dark">available</span>'}</td>
              <td class="text-end">
                ${(v.promoted || !CAN.promote) ? '' : `<button class="btn btn-sm btn-outline-success btn-promote"
                   data-model="${escapeHtml(name)}" data-version="${v.version}">Promote</button>`}
              </td>
            </tr>`);
        });
      });

      tbody.innerHTML = rows.length ? rows.join('') : `
        <tr><td colspan="9" class="text-center text-muted py-4">
          No trained models yet. Start a training job above, or create a stub checkpoint with
          <code>python scripts/make_stub_checkpoint.py</code>.</td></tr>`;

      document.querySelectorAll('.btn-promote').forEach((btn) => {
        btn.addEventListener('click', async () => {
          try {
            const res = await api('/model/promote', {
              method: 'POST',
              body: JSON.stringify({ model_name: btn.dataset.model, version: btn.dataset.version }),
            });
            toast(res.message, 'success');
            refreshModels();
          } catch (err) {
            toast(`Promotion failed: ${err.message}`);
          }
        });
      });
    } catch (err) {
      console.error(err);
    }
  }

  /* ---------- inference / reports page ---------- */

  let overlayUrls = [];
  let currentVolume = '';
  let sliceNames = [];

  function initPredict() {
    const form = document.getElementById('predict-form');
    if (!form) return;

    // Deep link from the dashboard: /reports?volume=<id>
    const preselect = new URLSearchParams(window.location.search).get('volume');
    if (preselect) {
      const select = document.getElementById('predict-volume');
      if ([...select.options].some((o) => o.value === preselect)) select.value = preselect;
    }

    const slider = document.getElementById('slice-slider');
    slider.addEventListener('input', () => showSlice(parseInt(slider.value, 10)));

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const volumeId = document.getElementById('predict-volume-name').value.trim()
        || document.getElementById('predict-volume').value;
      if (!volumeId) {
        toast('Select an uploaded volume or type a sample_data volume name.', 'warning');
        return;
      }

      const spinner = document.getElementById('predict-spinner');
      const results = document.getElementById('predict-results');
      const placeholder = document.getElementById('predict-placeholder');
      const submit = document.getElementById('predict-submit');

      placeholder.classList.add('d-none');
      results.classList.add('d-none');
      spinner.classList.remove('d-none');
      submit.disabled = true;

      try {
        const res = await api('/predict', {
          method: 'POST',
          body: JSON.stringify({
            volume_id: volumeId,
            model_name: document.getElementById('predict-model').value,
            version: document.getElementById('predict-version').value,
            generate_report: document.getElementById('predict-report').checked,
          }),
        });
        renderPredictResults(res, volumeId);
      } catch (err) {
        toast(`Inference failed: ${err.message}`);
        placeholder.classList.remove('d-none');
      } finally {
        spinner.classList.add('d-none');
        submit.disabled = false;
      }
    });
  }


  // Colours must match training/labels.py so the overlay, the PDF report and
  // this panel all name the same compartment the same way.
  const COMPARTMENT_COLORS = {
    IRF: 'rgb(255, 70, 70)',
    SRF: 'rgb(70, 150, 255)',
    PED: 'rgb(255, 195, 60)',
  };
  const COMPARTMENT_LONG = {
    IRF: 'Intraretinal fluid',
    SRF: 'Subretinal fluid',
    PED: 'Pigment epithelial detachment',
  };


  /* Whether this model ever saw this volume. A segmentation shown on a volume
   * the model memorised looks far better than the model is, and no reader can
   * tell by eye -- so it is stated, not implied. Mirrors the banner in
   * utils/report_pdf.py and training/inference.py::training_exposure. */
  const EXPOSURE_STYLE = {
    train: ['alert-danger', 'Seen in training'],
    validation: ['alert-warning', 'Used for model selection'],
    unseen: ['alert-success', 'Not seen by this model'],
    unknown: ['alert-secondary', 'Training exposure unknown'],
  };

  function renderExposure(exposure) {
    const box = document.getElementById('res-exposure');
    if (!box) return;
    if (!exposure) {
      box.classList.add('d-none');
      return;
    }
    const [cls, label] = EXPOSURE_STYLE[exposure.status] || EXPOSURE_STYLE.unknown;
    box.className = `alert ${cls} py-2 px-3 mb-3 small`;
    document.getElementById('res-exposure-label').textContent = `${label}: `;
    document.getElementById('res-exposure-detail').textContent = exposure.detail || '';
  }

  /* The colour key for the overlay image. Only the compartments this
   * checkpoint can actually predict are listed -- showing SRF and PED for a
   * 2-class model would imply the absence of fluid it was never able to find. */
  function renderLegend(classNames, numClasses) {
    const el = document.getElementById('overlay-legend');
    if (!el) return;
    const names = (classNames || []).filter((n) => n && n !== 'background');
    if (!names.length) {
      el.classList.add('d-none');
      return;
    }
    el.classList.remove('d-none');
    el.innerHTML = '<span class="text-muted">Overlay key:</span>'
      + names.map((n) => {
        const c = COMPARTMENT_COLORS[n] || 'rgb(150,150,150)';
        const long = COMPARTMENT_LONG[n] || n;
        return `<span class="d-inline-flex align-items-center gap-2">
            <span style="width:14px;height:14px;border-radius:3px;background:${c};
                         display:inline-block;border:1px solid rgba(0,0,0,.25)"></span>
            <span><strong>${n}</strong> <span class="text-muted">${long}</span></span>
          </span>`;
      }).join('');
  }

  /* The grid the areas were counted on. A pixel count means nothing without
   * it: the same eye measured on a different grid gives a different number,
   * which is why training/inference.py counts at native resolution and
   * records the dimensions alongside. */
  function renderMeasureBasis(res) {
    const el = document.getElementById('measure-basis');
    if (!el) return;
    if (!res.slice_width || !res.slice_height) {
      el.textContent = '';
      return;
    }
    const where = res.measured_at === 'native'
      ? 'at the B-scan’s native resolution'
      : `on the ${res.measured_at} grid`;
    el.innerHTML = `Areas counted ${where}, ${res.slice_width}&nbsp;&times;&nbsp;`
      + `${res.slice_height}&nbsp;px. Pixel counts compare across scans of these `
      + 'dimensions only — not across devices or acquisition settings.';
  }

  /* Side by side halves each image's width. On a 768x496 B-scan that leaves
   * too little to judge a boundary by, which matters because the overlay is
   * the evidence a reader checks the finding against. */
  function initSliceView() {
    const panes = document.getElementById('slice-panes');
    if (!panes) return;
    const original = document.getElementById('pane-original');
    const overlay = document.getElementById('pane-overlay');
    const apply = (mode) => {
      const both = mode === 'both';
      original.classList.toggle('d-none', mode === 'overlay');
      overlay.classList.toggle('d-none', mode === 'original');
      for (const pane of [original, overlay]) {
        pane.classList.toggle('col-md-6', both);
        pane.classList.toggle('col-12', !both);
      }
    };
    for (const radio of document.querySelectorAll('input[name="slice-view"]')) {
      radio.addEventListener('change', (e) => apply(e.target.value));
    }
    apply('both');
  }

  function renderAssessment(assessment) {
    const box = document.getElementById('res-assessment');
    if (!assessment) {
      box.classList.add('d-none');
      return;
    }

    const styles = {
      positive: { cls: 'alert-danger', icon: '●' },
      borderline: { cls: 'alert-warning', icon: '◐' },
      negative: { cls: 'alert-success', icon: '○' },
    };
    // Mirrors assessment.describe() in training/assessment.py, including the
    // split between calibrated and placeholder wording. Keep the two in step.
    //
    // Screening language is only available once the threshold is the frozen
    // calibrated rule. Against a placeholder it would read as a clinical
    // conclusion drawn from an arbitrary number, and the separate warning
    // banner below does not undo that -- readers keep the sentence and lose
    // the banner. Before calibration the finding is stated as a measurement
    // and the condition is named only to say it is not being inferred.
    const c = assessment.primary_compartment;
    const wording = assessment.calibrated === true ? {
      positive: `${c} present, consistent with ${assessment.condition}`,
      borderline: `Borderline ${c} — ${assessment.condition} screen inconclusive, review recommended`,
      negative: `No significant ${c} detected — ${assessment.condition} screen negative`,
    } : {
      positive: `Segmented ${c} above the placeholder threshold — measurement only, no ${assessment.condition} finding inferred`,
      borderline: `Segmented ${c} within the placeholder borderline band — measurement only, no ${assessment.condition} finding inferred`,
      negative: `Segmented ${c} below the placeholder threshold — measurement only, no ${assessment.condition} finding inferred`,
    };
    const style = styles[assessment.finding] || { cls: 'alert-secondary', icon: '' };

    box.className = `alert mb-3 ${style.cls}`;
    document.getElementById('res-finding-icon').textContent = style.icon;
    document.getElementById('res-finding').textContent =
      wording[assessment.finding] || assessment.finding;
    document.getElementById('res-rationale').textContent = assessment.rationale || '';

    const warn = document.getElementById('res-uncalibrated');
    warn.classList.toggle('d-none', assessment.calibrated === true);
    warn.textContent = assessment.calibrated
      ? ''
      : 'UNCALIBRATED THRESHOLD — placeholder value, not a clinical result.';

    document.getElementById('res-disclaimer').textContent = assessment.disclaimer || '';
    box.classList.remove('d-none');
  }

  function renderCompartments(classStats, assessment) {
    // The compartment tiles live in the same row as the pooled totals, so
    // only the tiles this function owns are cleared -- not the row.
    const row = document.getElementById('res-metrics');
    row.querySelectorAll('.js-compartment').forEach((el) => el.remove());
    if (!classStats || Object.keys(classStats).length === 0) {
      return;
    }

    const primary = assessment ? assessment.primary_compartment : null;
    let inserted = null;
    Object.entries(classStats).forEach(([name, stats]) => {
      const col = document.createElement('div');
      col.className = 'col-6 col-md-4 col-lg js-compartment';

      const isPrimary = name === primary;
      const swatch = COMPARTMENT_COLORS[name] || 'rgb(150,150,150)';
      const tile = document.createElement('div');
      tile.className = 'metric-tile h-100';
      if (isPrimary) tile.style.boxShadow = `inset 3px 0 0 ${swatch}`;

      const label = document.createElement('div');
      label.className = 'metric-label d-flex align-items-center gap-2';
      const dot = document.createElement('span');
      dot.style.cssText =
        `display:inline-block;width:10px;height:10px;border-radius:2px;background:${swatch}`;
      label.appendChild(dot);
      label.appendChild(document.createTextNode(name));
      label.title = COMPARTMENT_LONG[name] || name;

      const value = document.createElement('div');
      value.className = 'metric-value';
      value.textContent = (stats.total_volume_px || 0).toLocaleString();

      const sub = document.createElement('div');
      sub.className = 'metric-sub';
      sub.textContent = `px³ · ${stats.slice_count || 0} slice(s)`;

      tile.append(label, value, sub);
      col.appendChild(tile);
      // Before the pooled totals: a reader looks for the compartment volume
      // first, and the totals only make sense once it is known.
      row.insertBefore(col, inserted ? inserted.nextSibling : row.firstChild);
      inserted = col;
    });
  }

  // Populated from /api/me. The server enforces these independently;
  // this only stops the UI offering actions that would be refused.
  let CAN = { train: false, promote: false, override_compute: false };

  async function loadPermissions() {
    try {
      const res = await fetch('/api/me');
      if (!res.ok) return;
      const me = await res.json();
      CAN = me.permissions || CAN;
    } catch (e) { /* stay locked down on failure */ }
  }

  function renderPredictResults(res, volumeId) {
    currentVolume = volumeId;
    overlayUrls = res.overlay_urls;
    sliceNames = overlayUrls.map((u) => u.split('/').pop());

    document.getElementById('res-slices').textContent = res.num_slices;
    document.getElementById('res-lesion-slices').textContent = res.lesion_slice_count;
    document.getElementById('res-volume').textContent = res.total_lesion_volume_px.toLocaleString();
    document.getElementById('res-max-area').textContent = res.max_lesion_area_px.toLocaleString();
    document.getElementById('res-model').textContent = `${res.model_name} ${res.version}`;
    document.getElementById('res-mode').textContent = res.compute_mode;
    document.getElementById('res-encoder').textContent = res.encoder_name;

    renderAssessment(res.assessment);
    renderCompartments(res.class_stats, res.assessment);
    renderExposure(res.training_exposure);
    renderLegend(res.class_names, res.num_classes);
    renderMeasureBasis(res);

    const reportLink = document.getElementById('report-link');
    reportLink.classList.toggle('d-none', !res.report_url);
    if (res.report_url) reportLink.href = res.report_url;

    const slider = document.getElementById('slice-slider');
    slider.max = Math.max(overlayUrls.length - 1, 0);
    slider.value = Math.floor(overlayUrls.length / 2);

    document.getElementById('predict-results').classList.remove('d-none');
    showSlice(parseInt(slider.value, 10));
  }

  function showSlice(idx) {
    if (!overlayUrls.length) return;
    // Counted from one, to agree with the Slices tile beside it. The index
    // itself stays zero-based everywhere else; only the label is human.
    document.getElementById('slice-label').textContent =
      `slice ${idx + 1} of ${overlayUrls.length}`;
    document.getElementById('slice-overlay').src = overlayUrls[idx];
    document.getElementById('slice-original').src = `/api/slices/${currentVolume}/${sliceNames[idx]}`;
  }

  /* ---------- helpers ---------- */

  /* Dice values arrive as raw floats; show 4 decimals, or scientific
   * notation for the near-zero values an undertrained model produces. */
  function fmtDice(value) {
    if (value === null || value === undefined) return '–';
    if (value !== 0 && Math.abs(value) < 1e-4) return value.toExponential(2);
    return value.toFixed(4);
  }

  function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str ?? '';
    return div.innerHTML;
  }

  /* ---------- page entry points ---------- */

  async function initDashboard() {
    await loadPermissions();
    initDevicePanel();
    initUpload();
    initTraining();
    bindDeleteButtons();
    refreshJobs();
    refreshModels();
    setInterval(refreshJobs, JOB_POLL_MS);
  }

  function initReports() {
    initDevicePanel();
    initPredict();
    initSliceView();
  }

  return { initDashboard, initReports };
})();
