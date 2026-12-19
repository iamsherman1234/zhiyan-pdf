(() => {
  "use strict";

  const STORAGE_SIG_KEY = "zhiyan_pdf_signatures_v1";

  const state = {
    doc: {
      has_doc: false,
      filename: "",
      page_count: 0,
      can_undo: false,
      can_redo: false,
      pages: [],
    },
    currentPage: 0,
    zoom: 1.0,
    renderVersion: 1,
    tool: "edit-text",
    shapeKind: "rect",
    showBoxes: true,
    fieldsOpen: window.innerWidth >= 1024,
    drawerOpen: false,
    overlays: {}, // { [page_id]: Array<OverlayItem> }
    localUndo: [],
    localRedo: [],
    selectedId: null,
    editingTextOverlayId: null,
    fields: [], // current page reflowed fields
    activeFieldId: null,
    editingField: null,
    activeSelection: null, // { seg, start, end, text }
    fieldFilter: "",
    searchHits: {},
    savedSignatures: [],
    toolConfig: {
      textFontSize: 15,
      textFontFamily: "sans",
      textColor: "#161922",
      textBgColor: "transparent",
      textBold: false,
      textAlign: "left",
      redactColor: "#ffffff",
      highlightColor: "#ffe600",
      highlightOpacity: 0.35,
      drawColor: "#161922",
      drawWidth: 2.5,
      shapeColor: "#e06c4e",
      shapeFill: "transparent",
      shapeWidth: 2.2,
      stampText: "APPROVED",
      stampColor: "#dc2626",
    },
  };

  const $ = (id) => document.getElementById(id);
  const el = {
    appRoot: $("app"),
    pagePager: $("pagePager"),
    btnPrevPage: $("btnPrevPage"),
    btnNextPage: $("btnNextPage"),
    pagerText: $("pagerText"),
    btnToggleFields: $("btnToggleFields"),
    topFieldsCount: $("topFieldsCount"),
    btnCloseFields: $("btnCloseFields"),
    fieldsSidebar: $("fieldsSidebar"),
    drawerBackdrop: $("drawerBackdrop"),
    btnCloseDrawer: $("btnCloseDrawer"),
    importDropdown: $("importDropdown"),
    btnImportTrigger: $("btnImportTrigger"),
    importMenu: $("importMenu"),
    btnImportJson: $("btnImportJson"),
    btnExportJson: $("btnExportJson"),
    chkShowBoxes: $("chkShowBoxes"),
    btnUndo: $("btnUndo"),
    btnRedo: $("btnRedo"),
    btnZoomOut: $("btnZoomOut"),
    btnZoomIn: $("btnZoomIn"),
    btnZoomFit: $("btnZoomFit"),
    zoomLabel: $("zoomLabel"),
    btnToggleDrawer: $("btnToggleDrawer"),
    btnResetPage: $("btnResetPage"),
    exportImageDropdown: $("exportImageDropdown"),
    btnExportImgTrigger: $("btnExportImgTrigger"),
    exportImgMenu: $("exportImgMenu"),
    btnExportPdf: $("btnExportPdf"),
    fieldsCountPill: $("fieldsCountPill"),
    fieldFilterInput: $("fieldFilterInput"),
    fieldsList: $("fieldsList"),
    canvasStage: $("canvasStage"),
    stageHintBar: $("stageHintBar"),
    excelFormatBar: $("excelFormatBar"),
    wbFieldBadge: $("wbFieldBadge"),
    stageDocMeta: $("stageDocMeta"),
    emptyDropzone: $("emptyDropzone"),
    btnDropSelect: $("btnDropSelect"),
    btnDropNewBlank: $("btnDropNewBlank"),
    pageScroll: $("pageScroll"),
    pageWrapper: $("pageWrapper"),
    pageImage: $("pageImage"),
    textBlocksLayer: $("textBlocksLayer"),
    searchHighlightsLayer: $("searchHighlightsLayer"),
    drawSvgLayer: $("drawSvgLayer"),
    overlayItemsLayer: $("overlayItemsLayer"),
    interactionLayer: $("interactionLayer"),
    snapGuidesLayer: $("snapGuidesLayer"),
    selectionQuickBar: $("selectionQuickBar"),
    btnSqbEdit: $("btnSqbEdit"),
    btnSqbErase: $("btnSqbErase"),
    btnSqbCopy: $("btnSqbCopy"),
    wysiwygEditor: $("wysiwygEditor"),
    wysiwygInput: $("wysiwygInput"),
    wbSizeDown: $("wbSizeDown"),
    wbFontSize: $("wbFontSize"),
    wbSizeUp: $("wbSizeUp"),
    wbFontFamily: $("wbFontFamily"),
    wbBold: $("wbBold"),
    wbItalic: $("wbItalic"),
    wbTextColor: $("wbTextColor"),
    wbBgColor: $("wbBgColor"),
    wbAlign: $("wbAlign"),
    wbMatchNeighbor: $("wbMatchNeighbor"),
    wbApply: $("wbApply"),
    wbResetPos: $("wbResetPos"),
    wbErase: $("wbErase"),
    wbCancel: $("wbCancel"),
    rightDrawer: $("rightDrawer"),
    thumbList: $("thumbList"),
    btnInsertPageDoc: $("btnInsertPageDoc"),
    btnInsertBlank: $("btnInsertBlank"),
    inspectorBody: $("inspectorBody"),
    btnWatermark: $("btnWatermark"),
    pendingCommitBox: $("pendingCommitBox"),
    pendingCount: $("pendingCount"),
    btnCommitOverlays: $("btnCommitOverlays"),
    searchInput: $("searchInput"),
    btnSearchRun: $("btnSearchRun"),
    searchSummary: $("searchSummary"),
    searchResultsList: $("searchResultsList"),
    splitRangeInput: $("splitRangeInput"),
    exportFilenameInput: $("exportFilenameInput"),
    btnSplitExport: $("btnSplitExport"),
    importPageSize: $("importPageSize"),
    statusMessage: $("statusMessage"),
    statusPageInfo: $("statusPageInfo"),
    fileInputOpen: $("fileInputOpen"),
    fileInputInsert: $("fileInputInsert"),
    fileInputImageOverlay: $("fileInputImageOverlay"),
    fileInputJson: $("fileInputJson"),
    signatureModal: $("signatureModal"),
    sigCanvas: $("sigCanvas"),
    sigColor: $("sigColor"),
    sigWidth: $("sigWidth"),
    btnClearSigPad: $("btnClearSigPad"),
    btnCloseSigModal: $("btnCloseSigModal"),
    btnCancelSigModal: $("btnCancelSigModal"),
    btnSavePlaceSig: $("btnSavePlaceSig"),
    watermarkModal: $("watermarkModal"),
    wmText: $("wmText"),
    wmFontSize: $("wmFontSize"),
    wmAngle: $("wmAngle"),
    wmColor: $("wmColor"),
    wmOpacity: $("wmOpacity"),
    wmOpacityVal: $("wmOpacityVal"),
    wmRange: $("wmRange"),
    btnCloseWmModal: $("btnCloseWmModal"),
    btnCancelWmModal: $("btnCancelWmModal"),
    btnApplyWatermark: $("btnApplyWatermark"),
    toast: $("toast"),
  };

  let toastTimer = null;
  function showToast(msg, isError = false) {
    el.toast.textContent = msg;
    el.toast.className = isError ? "toast error" : "toast";
    el.toast.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => {
      el.toast.hidden = true;
    }, isError ? 3600 : 2200);
  }

  function setStatus(msg) {
    el.statusMessage.textContent = msg;
  }

  function uid() {
    return "ov_" + Math.random().toString(36).slice(2, 10);
  }

  function currentPageObj() {
    if (!state.doc.has_doc || !state.doc.pages.length) return null;
    return state.doc.pages[state.currentPage] || null;
  }

  function currentPageOverlays() {
    const pg = currentPageObj();
    if (!pg) return [];
    if (!state.overlays[pg.page_id]) {
      state.overlays[pg.page_id] = [];
    }
    return state.overlays[pg.page_id];
  }

  function totalPendingOverlays() {
    let cnt = 0;
    for (const k of Object.keys(state.overlays)) {
      cnt += (state.overlays[k] || []).length;
    }
    return cnt;
  }

  function pushLocalUndo() {
    state.localUndo.push(JSON.stringify(state.overlays));
    if (state.localUndo.length > 30) state.localUndo.shift();
    state.localRedo = [];
    updateToolbarButtons();
  }

  function loadSavedSignatures() {
    try {
      const raw = localStorage.getItem(STORAGE_SIG_KEY);
      state.savedSignatures = raw ? JSON.parse(raw) : [];
    } catch {
      state.savedSignatures = [];
    }
  }

  function persistSavedSignatures() {
    try {
      localStorage.setItem(STORAGE_SIG_KEY, JSON.stringify(state.savedSignatures));
    } catch {
      // Ignore quota
    }
  }

  async function apiJson(url, options = {}) {
    const res = await fetch(url, options);
    const data = await res.json().catch(() => ({ ok: false, error: "Failed to parse server response" }));
    if (!res.ok || !data.ok) {
      throw new Error(data.error || `Request failed (${res.status})`);
    }
    return data;
  }

  function updateToolbarButtons() {
    const hasDoc = state.doc.has_doc;
    const pending = totalPendingOverlays();

    el.btnUndo.disabled = !hasDoc || (state.localUndo.length === 0 && !state.doc.can_undo);
    el.btnRedo.disabled = !hasDoc || (state.localRedo.length === 0 && !state.doc.can_redo);
    el.btnImportJson.disabled = !hasDoc;
    el.btnExportJson.disabled = !hasDoc;
    el.btnResetPage.disabled = !hasDoc;
    el.btnExportImgTrigger.disabled = !hasDoc;
    el.btnExportPdf.disabled = !hasDoc;
    el.btnWatermark.disabled = !hasDoc;
    el.btnInsertPageDoc.disabled = !hasDoc;
    el.btnInsertBlank.disabled = !hasDoc;
    el.btnSplitExport.disabled = !hasDoc;

    el.pagePager.hidden = !hasDoc || state.doc.page_count <= 1;
    if (hasDoc) {
      el.pagerText.textContent = `${state.currentPage + 1} / ${state.doc.page_count}`;
      el.btnPrevPage.disabled = state.currentPage <= 0;
      el.btnNextPage.disabled = state.currentPage >= state.doc.page_count - 1;
    }

    el.pendingCommitBox.hidden = pending === 0;
    el.pendingCount.textContent = String(pending);
  }

  function updateHeaderMeta() {
    if (!state.doc.has_doc) {
      el.stageDocMeta.textContent = "No document open";
      el.statusPageInfo.textContent = "";
      return;
    }
    el.stageDocMeta.textContent = `Document: ${state.doc.filename} · Page ${state.currentPage + 1} / ${state.doc.page_count}`;
    const pg = currentPageObj();
    if (pg) {
      el.statusPageInfo.textContent = `Page ${state.currentPage + 1} / ${state.doc.page_count} · ${Math.round(pg.width)} × ${Math.round(pg.height)} pt`;
    }
  }

  function syncPanelsLayout() {
    const hasDoc = state.doc.has_doc;
    const isOverlayMode = window.innerWidth < 1024;
    if (el.appRoot) {
      el.appRoot.classList.toggle("no-doc", !hasDoc);
    }
    if (el.btnToggleFields) {
      el.btnToggleFields.hidden = !hasDoc;
      el.btnToggleFields.classList.toggle("active", hasDoc && state.fieldsOpen);
    }
    if (el.fieldsSidebar) {
      el.fieldsSidebar.hidden = !hasDoc || !state.fieldsOpen;
    }
    if (el.rightDrawer) {
      el.rightDrawer.hidden = !state.drawerOpen;
    }
    if (el.btnToggleDrawer) {
      el.btnToggleDrawer.classList.toggle("active", state.drawerOpen);
    }
    if (el.drawerBackdrop) {
      const showBackdrop = isOverlayMode && ((hasDoc && state.fieldsOpen) || state.drawerOpen);
      el.drawerBackdrop.hidden = !showBackdrop;
    }
  }

  function applyDocState(docInfo, keepPage = true, preloadedFields = null) {
    const wasHasDoc = state.doc.has_doc;
    state.doc = docInfo;
    if (!docInfo.has_doc || docInfo.page_count === 0) {
      state.currentPage = 0;
      state.fields = [];
      state.drawerOpen = false;
      el.emptyDropzone.hidden = false;
      el.pageScroll.hidden = true;
      renderFieldsSidebar();
    } else {
      el.emptyDropzone.hidden = true;
      el.pageScroll.hidden = false;
      if (!wasHasDoc) {
        state.fieldsOpen = window.innerWidth >= 1024;
      }
      if (!keepPage || state.currentPage >= docInfo.page_count) {
        state.currentPage = Math.max(0, Math.min(state.currentPage, docInfo.page_count - 1));
      }
      if (!el.exportFilenameInput.value.trim()) {
        el.exportFilenameInput.placeholder = docInfo.filename;
      }
    }

    const validIds = new Set((docInfo.pages || []).map((p) => p.page_id));
    for (const pid of Object.keys(state.overlays)) {
      if (!validIds.has(pid)) delete state.overlays[pid];
    }

    state.renderVersion += 1;
    syncPanelsLayout();
    updateHeaderMeta();
    updateToolbarButtons();
    if (state.drawerOpen) {
      renderThumbnails();
    }
    if (docInfo.has_doc) {
      renderCurrentPage(preloadedFields);
    }
  }

  async function commitPendingOverlays(silent = false) {
    if (totalPendingOverlays() === 0) return;
    const res = await apiJson("/api/doc/commit-overlays", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ overlays: state.overlays }),
    });
    state.overlays = {};
    state.localUndo = [];
    state.localRedo = [];
    state.selectedId = null;
    applyDocState(res.doc, true);
    if (!silent) showToast("Annotations flattened to PDF");
  }

  // Smooth page image preloading to eliminate flicker during live typing
  let pageImgLoadSeq = 0;
  function updatePageImageSmooth(url) {
    const seq = ++pageImgLoadSeq;
    const pre = new Image();
    pre.onload = () => {
      if (seq === pageImgLoadSeq) {
        el.pageImage.src = url;
      }
    };
    pre.src = url;
  }

  function renderCurrentPage(preloadedFields = null) {
    const pg = currentPageObj();
    if (!pg) return;
    const displayW = Math.round(pg.width * state.zoom);
    const displayH = Math.round(pg.height * state.zoom);
    el.pageWrapper.style.width = `${displayW}px`;
    el.pageWrapper.style.height = `${displayH}px`;
    el.pageWrapper.classList.toggle("show-boxes", state.showBoxes);
    el.pageWrapper.classList.toggle("tool-edit-text", state.tool === "edit-text");
    el.zoomLabel.textContent = `${Math.round(state.zoom * 100)}%`;

    const backendZoom = Math.min(3.2, Math.max(1.8, state.zoom * (window.devicePixelRatio || 1)));
    const imgUrl = `/api/doc/page/${state.currentPage}/render?zoom=${backendZoom.toFixed(2)}&v=${state.renderVersion}`;
    if (!el.pageImage.getAttribute("src")) {
      el.pageImage.src = imgUrl;
    } else {
      updatePageImageSmooth(imgUrl);
    }

    el.drawSvgLayer.setAttribute("viewBox", `0 0 ${pg.width} ${pg.height}`);
    el.snapGuidesLayer.setAttribute("viewBox", `0 0 ${pg.width} ${pg.height}`);
    el.snapGuidesLayer.innerHTML = "";

    hideSelectionQuickBar();
    closeWysiwygEditor();
    renderSearchHighlights();
    renderOverlays();
    updateInteractionLayerClass();

    if (Array.isArray(preloadedFields)) {
      state.fields = preloadedFields;
      renderPaperFieldBoxes();
      renderFieldsSidebar();
    } else {
      loadPageFields();
    }
  }

  function updateInteractionLayerClass() {
    const activeDrawTools = ["text", "redact", "highlight", "draw", "shape"];
    const isDrawingTool = activeDrawTools.includes(state.tool);
    el.interactionLayer.classList.toggle("active", isDrawingTool);
    el.interactionLayer.classList.toggle("mode-text", state.tool === "text");
  }

  async function loadPageFields() {
    if (!state.doc.has_doc) return;
    try {
      const data = await apiJson(`/api/doc/page/${state.currentPage}/fields`);
      state.fields = data.fields || [];
      renderPaperFieldBoxes();
      renderFieldsSidebar();
      if (state.fields.length === 0) {
        setStatus("No selectable text layer detected on this page (possibly scanned). Use Whiteout + Add Text under Pages & Tools.");
      } else {
        setStatus(`Detected ${state.fields.length} editable field${state.fields.length === 1 ? "" : "s"} · Edit on the left or click directly on the page`);
      }
    } catch (err) {
      showToast(err.message, true);
    }
  }

  function syncFormatBarForField(field) {
    if (!field) {
      el.excelFormatBar.hidden = true;
      el.stageHintBar.hidden = false;
      return;
    }
    el.wbFontSize.value = String(field.font_size || 12);
    el.wbFontFamily.value = field.font_family || "auto";
    el.wbBold.classList.toggle("active", !!field.is_bold);
    el.wbItalic.classList.toggle("active", !!field.is_italic);
    el.wbTextColor.value = field.color || "#161922";
    el.wbBgColor.value = field.bg_color || "#ffffff";
    el.wbAlign.value = field.align || "left";
    el.wbResetPos.hidden = !field.moved;
    const alignLabel = field.align === "right" ? "Right" : field.align === "center" ? "Center" : "Left";
    const ocrLabel = field.is_ocr ? " · OCR" : "";
    el.wbFieldBadge.textContent = `#${field.order} · ${alignLabel}${ocrLabel}`;
    el.stageHintBar.hidden = true;
    el.excelFormatBar.hidden = false;
  }

  function findNearestNeighborField(target) {
    if (!target || state.fields.length < 2) return null;
    const tcx = (target.bbox[0] + target.bbox[2]) / 2;
    const tcy = (target.bbox[1] + target.bbox[3]) / 2;
    let best = null;
    let bestScore = Infinity;
    for (const f of state.fields) {
      if (f.id === target.id) continue;
      const fcx = (f.bbox[0] + f.bbox[2]) / 2;
      const fcy = (f.bbox[1] + f.bbox[3]) / 2;
      const sameLeftBonus = Math.abs(f.bbox[0] - target.bbox[0]) < 14 ? 0.55 : 1.0;
      const score = (Math.abs(fcy - tcy) + Math.abs(fcx - tcx) * 0.25) * sameLeftBonus;
      if (score < bestScore) {
        bestScore = score;
        best = f;
      }
    }
    return best;
  }

  async function applyActiveFieldStyle(updates, preserveInlineFocus = false) {
    const targetId = state.editingField?.id || state.activeFieldId;
    if (!targetId) return;
    const fromSidebar = !state.editingField;
    // Update inline editor preview immediately if open
    if (state.editingField) {
      if (updates.font_size !== undefined) el.wbFontSize.value = String(updates.font_size);
      if (updates.font_family !== undefined) el.wbFontFamily.value = updates.font_family;
      if (updates.bold !== undefined) el.wbBold.classList.toggle("active", !!updates.bold);
      if (updates.italic !== undefined) el.wbItalic.classList.toggle("active", !!updates.italic);
      if (updates.color !== undefined) el.wbTextColor.value = updates.color;
      if (updates.bg_color !== undefined) el.wbBgColor.value = updates.bg_color;
      if (updates.align !== undefined) el.wbAlign.value = updates.align;
      syncWysiwygVisualStyle();
      const payload = { ...updates, text: el.wysiwygInput.value };
      await commitFieldUpdate(targetId, payload, true);
      const updated = state.fields.find((f) => f.id === targetId);
      if (updated) {
        state.editingField = updated;
        syncFormatBarForField(updated);
      }
      if (preserveInlineFocus) el.wysiwygInput.focus();
      return;
    }
    await commitFieldUpdate(targetId, updates, fromSidebar);
    const updated = state.fields.find((f) => f.id === targetId);
    if (updated) {
      syncFormatBarForField(updated);
      const activeCard = el.fieldsList.querySelector(`.field-card[data-field-id="${targetId}"]`);
      if (activeCard) {
        const szEl = activeCard.querySelector(".fc-style-size");
        if (szEl) szEl.textContent = `${updated.font_size}pt`;
        const bBtn = activeCard.querySelector("[data-fc-bold]");
        if (bBtn) bBtn.classList.toggle("active", !!updated.is_bold);
        const iBtn = activeCard.querySelector("[data-fc-italic]");
        if (iBtn) iBtn.classList.toggle("active", !!updated.is_italic);
      }
    }
  }

  function setActiveFieldHighlight(fieldId, scrollPaper = false, scrollSidebar = false) {
    state.activeFieldId = fieldId;
    el.textBlocksLayer.querySelectorAll(".field-hotspot").forEach((node) => {
      const match = node.dataset.fieldId === fieldId;
      node.classList.toggle("active", match);
      if (match && scrollPaper) {
        node.scrollIntoView({ behavior: "smooth", block: "nearest", inline: "nearest" });
      }
    });
    el.fieldsList.querySelectorAll(".field-card").forEach((card) => {
      const match = card.dataset.fieldId === fieldId;
      card.classList.toggle("active", match);
      if (match && scrollSidebar) {
        card.scrollIntoView({ behavior: "smooth", block: "nearest" });
      }
    });
    const activeField = state.fields.find((f) => f.id === fieldId);
    if (activeField) {
      syncFormatBarForField(activeField);
    } else if (!state.editingField) {
      syncFormatBarForField(null);
    }
  }

  // Left Sidebar: Editable Fields List (Bidirectional Sync)
  const fieldUpdateTimers = new Map();
  function scheduleFieldUpdateFromSidebar(field, newText) {
    if (fieldUpdateTimers.has(field.id)) {
      clearTimeout(fieldUpdateTimers.get(field.id));
    }
    const timer = setTimeout(async () => {
      fieldUpdateTimers.delete(field.id);
      await commitFieldUpdate(field.id, { text: newText }, true);
    }, 220);
    fieldUpdateTimers.set(field.id, timer);
  }

  async function commitFieldUpdate(fieldId, updates, fromSidebar = false) {
    try {
      await commitPendingOverlays(true);
      const res = await apiJson(`/api/doc/page/${state.currentPage}/fields/update`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ field_id: fieldId, updates }),
      });

      state.doc = res.doc;
      state.fields = res.fields || [];
      state.renderVersion += 1;
      updateHeaderMeta();
      updateToolbarButtons();

      const pg = currentPageObj();
      if (pg) {
        const backendZoom = Math.min(3.2, Math.max(1.8, state.zoom * (window.devicePixelRatio || 1)));
        updatePageImageSmooth(`/api/doc/page/${state.currentPage}/render?zoom=${backendZoom.toFixed(2)}&v=${state.renderVersion}`);
      }
      renderPaperFieldBoxes();

      if (fromSidebar) {
        // Keep active textarea focused without rebuilding DOM under cursor; just update badges
        syncSidebarBadges();
      } else {
        renderFieldsSidebar();
        setActiveFieldHighlight(fieldId, false, true);
      }
      if (state.drawerOpen) {
        renderThumbnails();
      }
    } catch (err) {
      showToast(err.message, true);
    }
  }

  function syncSidebarBadges() {
    const byId = new Map(state.fields.map((f) => [f.id, f]));
    el.fieldsList.querySelectorAll(".field-card").forEach((card) => {
      const f = byId.get(card.dataset.fieldId);
      if (!f) return;
      const meta = card.querySelector(".field-card-meta");
      if (meta) {
        meta.innerHTML = buildFieldMetaHtml(f);
      }
      const inp = card.querySelector(".field-card-input");
      if (inp && document.activeElement !== inp && inp.value !== f.text) {
        inp.value = f.text;
      }
    });
  }

  function buildFieldMetaHtml(f) {
    let badges = "";
    if (f.edited) badges += '<span class="field-badge edited">Edited</span>';
    if (f.moved) badges += '<span class="field-badge moved">Moved</span>';
    if (f.shifted) badges += '<span class="field-badge shifted">Shifted</span>';
    return `${badges}<span>#${f.order} · ${f.id}</span>`;
  }

  function renderFieldsSidebar() {
    const total = state.fields.length;
    el.fieldsCountPill.textContent = `${total} field${total === 1 ? "" : "s"}`;
    if (el.topFieldsCount) {
      el.topFieldsCount.textContent = String(total);
    }

    if (!state.doc.has_doc) {
      el.fieldsList.innerHTML =
        '<div class="fields-empty">Import a document to automatically detect editable text fields on each page.</div>';
      return;
    }

    if (total === 0) {
      el.fieldsList.innerHTML =
        '<div class="fields-empty">No editable text fields detected on this page.<br/><br/>For handwritten or complex textured images, open Pages &amp; Tools and use Whiteout + Add Text.</div>';
      return;
    }

    const q = state.fieldFilter.trim().toLowerCase();
    const filtered = q
      ? state.fields.filter(
          (f) =>
            f.label.toLowerCase().includes(q) ||
            f.id.toLowerCase().includes(q) ||
            f.text.toLowerCase().includes(q)
        )
      : state.fields;

    if (!filtered.length) {
      el.fieldsList.innerHTML = '<div class="fields-empty">No fields match this search query</div>';
      return;
    }

    el.fieldsList.innerHTML = "";
    for (const f of filtered) {
      const card = document.createElement("div");
      card.className = "field-card" + (f.id === state.activeFieldId ? " active" : "");
      card.dataset.fieldId = f.id;

      const top = document.createElement("div");
      top.className = "field-card-top";

      const lbl = document.createElement("span");
      lbl.className = "field-card-label";
      lbl.textContent = f.label;
      lbl.title = f.label;

      const meta = document.createElement("div");
      meta.className = "field-card-meta";
      meta.innerHTML = buildFieldMetaHtml(f);

      top.append(lbl, meta);

      const isMultiline = f.text.includes("\n") || f.text.length > 36;
      const inp = document.createElement(isMultiline ? "textarea" : "input");
      if (!isMultiline) inp.type = "text";
      else inp.rows = Math.min(4, Math.max(2, f.text.split("\n").length));
      inp.className = "field-card-input";
      inp.value = f.text;
      inp.placeholder = "Leave empty to erase this field";

      inp.addEventListener("focus", () => {
        setActiveFieldHighlight(f.id, true, false);
      });
      inp.addEventListener("input", () => {
        scheduleFieldUpdateFromSidebar(f, inp.value);
      });

      const styleRow = document.createElement("div");
      styleRow.className = "field-card-style-row";
      styleRow.addEventListener("mousedown", (ev) => {
        ev.preventDefault();
        ev.stopPropagation();
      });

      const btnDec = document.createElement("button");
      btnDec.type = "button";
      btnDec.className = "fc-style-btn";
      btnDec.textContent = "A−";
      btnDec.title = "Decrease font size −0.5pt (Shift −2pt)";
      btnDec.onclick = (ev) => {
        const cur = state.fields.find((x) => x.id === f.id) || f;
        const step = ev.shiftKey ? 2.0 : 0.5;
        const nextSize = Number(Math.max(5, (cur.font_size || 12) - step).toFixed(1));
        applyActiveFieldStyle({ font_size: nextSize });
      };

      const sizeLbl = document.createElement("span");
      sizeLbl.className = "fc-style-size";
      sizeLbl.textContent = `${f.font_size}pt`;

      const btnInc = document.createElement("button");
      btnInc.type = "button";
      btnInc.className = "fc-style-btn";
      btnInc.textContent = "A+";
      btnInc.title = "Increase font size +0.5pt (Shift +2pt)";
      btnInc.onclick = (ev) => {
        const cur = state.fields.find((x) => x.id === f.id) || f;
        const step = ev.shiftKey ? 2.0 : 0.5;
        const nextSize = Number(Math.min(96, (cur.font_size || 12) + step).toFixed(1));
        applyActiveFieldStyle({ font_size: nextSize });
      };

      const btnB = document.createElement("button");
      btnB.type = "button";
      btnB.className = "fc-style-btn" + (f.is_bold ? " active" : "");
      btnB.dataset.fcBold = "1";
      btnB.innerHTML = "<strong>B</strong>";
      btnB.title = "Toggle bold";
      btnB.onclick = () => {
        const cur = state.fields.find((x) => x.id === f.id) || f;
        applyActiveFieldStyle({ bold: !cur.is_bold });
      };

      const btnI = document.createElement("button");
      btnI.type = "button";
      btnI.className = "fc-style-btn" + (f.is_italic ? " active" : "");
      btnI.dataset.fcItalic = "1";
      btnI.innerHTML = "<em>I</em>";
      btnI.title = "Toggle italic";
      btnI.onclick = () => {
        const cur = state.fields.find((x) => x.id === f.id) || f;
        applyActiveFieldStyle({ italic: !cur.is_italic });
      };

      const btnMatch = document.createElement("button");
      btnMatch.type = "button";
      btnMatch.className = "fc-style-btn match-btn";
      btnMatch.textContent = "Match Row";
      btnMatch.title = "Copy font size, weight, and color from the nearest row";
      btnMatch.onclick = () => {
        const cur = state.fields.find((x) => x.id === f.id) || f;
        const nb = findNearestNeighborField(cur);
        if (!nb) {
          showToast("No neighboring fields available on this page", true);
          return;
        }
        applyActiveFieldStyle({
          font_size: nb.font_size,
          bold: !!nb.is_bold,
          italic: !!nb.is_italic,
          font_family: nb.font_family || "auto",
          color: nb.color || "#161922",
        });
        showToast(`Matched row "${nb.label}" (${nb.font_size}pt${nb.is_bold ? " bold" : ""})`);
      };

      styleRow.append(btnDec, sizeLbl, btnInc, btnB, btnI, btnMatch);
      card.append(top, inp, styleRow);
      el.fieldsList.appendChild(card);
    }
  }

  // Right Paper Layer: Red Dashed Hotspots + Exact Transparent Selectable Text
  function cssFontForStyle(style) {
    if (style === "serif") return '"Times New Roman", "Songti SC", Georgia, serif';
    if (style === "mono") return '"Courier New", Menlo, Monaco, monospace';
    if (style === "cjk_sans") return '"STHeiti", "PingFang SC", "Hiragino Sans GB", sans-serif';
    return 'Arial, "PingFang SC", "Hiragino Sans GB", sans-serif';
  }

  function hideSelectionQuickBar() {
    el.selectionQuickBar.hidden = true;
    state.activeSelection = null;
  }

  function renderPaperFieldBoxes() {
    const pg = currentPageObj();
    if (!pg) return;
    const isEditMode = state.tool === "edit-text";
    el.textBlocksLayer.hidden = !isEditMode;
    el.textBlocksLayer.innerHTML = "";
    if (!isEditMode) return;

    const s = state.zoom;
    const spansToFit = [];

    for (const f of state.fields) {
      const [x0, y0, x1, y1] = f.bbox;
      const boxW = Math.max(10, (x1 - x0) * s);
      const boxH = Math.max(10, (y1 - y0) * s);

      // Clean Excel-style hotspot frame: single click edits directly, Alt+drag optionally moves
      const hotspot = document.createElement("div");
      hotspot.className =
        "field-hotspot" +
        (f.edited ? " edited" : "") +
        (f.moved ? " moved" : "") +
        (f.shifted ? " shifted" : "") +
        (f.id === state.activeFieldId ? " active" : "");
      hotspot.dataset.fieldId = f.id;
      hotspot.title = "Click to edit text/numbers (Option/Alt + drag to nudge position)";
      hotspot.style.left = `${x0 * s - 2}px`;
      hotspot.style.top = `${y0 * s - 1}px`;
      hotspot.style.width = `${boxW + 4}px`;
      hotspot.style.height = `${boxH + 2}px`;
      hotspot.addEventListener("mousedown", async (ev) => {
        if (ev.button !== 0) return;
        if (ev.altKey) {
          ev.stopPropagation();
          ev.preventDefault();
          startFieldDrag(f, ev);
          return;
        }
        ev.stopPropagation();
        ev.preventDefault();
        if (state.editingField && state.editingField.id !== f.id) {
          if (el.wysiwygInput.value !== state.editingField.text) {
            await submitWysiwygEdit(el.wysiwygInput.value);
            const refreshed = state.fields.find((item) => item.id === f.id) || f;
            openWysiwygEditor(refreshed, [0, (refreshed.text || "").length]);
            return;
          }
          closeWysiwygEditor();
        }
        openWysiwygEditor(f, [0, (f.text || "").length]);
      });
      el.textBlocksLayer.appendChild(hotspot);

      // Selectable transparent text lines aligned with rendered PDF
      const lines = f.lines && f.lines.length ? f.lines : [f.text];
      const lineXs = f.line_xs && f.line_xs.length ? f.line_xs : [x0];
      const lineStep = f.font_size * 1.28;
      lines.forEach((lnText, li) => {
        if (!lnText && lines.length > 1) return;
        const lx = li < lineXs.length ? lineXs[li] : x0;
        const span = document.createElement("span");
        span.className = "pdf-text-seg";
        span.dataset.fieldId = f.id;
        span.dataset.lineIdx = String(li);
        span.textContent = lnText || " ";
        span.style.left = `${lx * s}px`;
        span.style.top = `${(y0 + li * lineStep) * s}px`;
        span.style.height = `${Math.max(8, f.font_size * 1.18 * s)}px`;
        span.style.fontSize = `${Math.max(5, f.font_size * s)}px`;
        span.style.fontWeight = f.is_bold ? "700" : "400";
        span.style.fontStyle = f.is_italic ? "italic" : "normal";
        span.style.fontFamily = cssFontForStyle(f.font_style);
        span.addEventListener("mousedown", (ev) => {
          if (ev.altKey) {
            ev.stopPropagation();
            ev.preventDefault();
            startFieldDrag(f, ev);
          }
        });
        el.textBlocksLayer.appendChild(span);
        if (lines.length === 1) {
          spansToFit.push({ span, targetW: boxW });
        }
      });
    }

    for (const item of spansToFit) {
      const natW = item.span.getBoundingClientRect().width;
      if (natW > 2) {
        const ratio = item.targetW / natW;
        item.span.style.transform = `scaleX(${ratio.toFixed(4)})`;
      }
    }
  }

  // Magnetic Snap Dragging for PDF Text Fields
  let isDraggingField = false;

  function computeMagneticSnap(field, rawX0, rawY0, pgW, pgH, disableSnap) {
    const [fx0, fy0, fx1, fy1] = field.bbox;
    const fw = Math.max(4, fx1 - fx0);
    const fh = Math.max(6, fy1 - fy0);
    const baseOffY = (field.origin?.[1] ?? fy1 - field.font_size * 0.2) - fy0;
    const rawX1 = rawX0 + fw;
    const rawCx = rawX0 + fw / 2;
    const rawY1 = rawY0 + fh;
    const rawCy = rawY0 + fh / 2;
    const rawBaseY = rawY0 + baseOffY;

    if (disableSnap) {
      return { x0: rawX0, y0: rawY0, guides: [] };
    }

    const THRESH = 5.0;
    let bestX = { dist: THRESH + 0.01, x0: rawX0, guide: null };
    let bestY = { dist: THRESH + 0.01, y0: rawY0, guide: null };

    // Page center X snap
    const pageMidX = pgW / 2;
    const dPageMid = Math.abs(rawCx - pageMidX);
    if (dPageMid < bestX.dist) {
      bestX = {
        dist: dPageMid,
        x0: pageMidX - fw / 2,
        guide: { axis: "x", pos: pageMidX, label: "Page Center" },
      };
    }

    for (const other of state.fields) {
      if (other.id === field.id) continue;
      const [ox0, oy0, ox1, oy1] = other.bbox;
      const ocx = (ox0 + ox1) / 2;
      const ocy = (oy0 + oy1) / 2;
      const obaseY = other.origin?.[1] ?? oy1 - other.font_size * 0.2;

      const xCandidates = [
        [Math.abs(rawX0 - ox0), ox0, ox0, "Align Left"],
        [Math.abs(rawX1 - ox1), ox1 - fw, ox1, "Align Right"],
        [Math.abs(rawCx - ocx), ocx - fw / 2, ocx, "Align Center"],
        [Math.abs(rawX1 - (ox0 - 4)), ox0 - 4 - fw, ox0 - 2, "Snap Left"],
        [Math.abs(rawX0 - (ox1 + 4)), ox1 + 4, ox1 + 2, "Snap Right"],
      ];
      for (const [d, candX0, gPos, lbl] of xCandidates) {
        if (d < bestX.dist) {
          bestX = { dist: d, x0: candX0, guide: { axis: "x", pos: gPos, label: lbl } };
        }
      }

      const yCandidates = [
        [Math.abs(rawBaseY - obaseY), obaseY - baseOffY, obaseY, "Baseline"],
        [Math.abs(rawY0 - oy0), oy0, oy0, "Align Top"],
        [Math.abs(rawY1 - oy1), oy1 - fh, oy1, "Align Bottom"],
        [Math.abs(rawCy - ocy), ocy - fh / 2, ocy, "Center Y"],
      ];
      for (const [d, candY0, gPos, lbl] of yCandidates) {
        if (d < bestY.dist) {
          bestY = { dist: d, y0: candY0, guide: { axis: "y", pos: gPos, label: lbl } };
        }
      }
    }

    const guides = [];
    if (bestX.guide) guides.push(bestX.guide);
    if (bestY.guide) guides.push(bestY.guide);

    return {
      x0: Math.max(4, Math.min(pgW - 4 - fw, bestX.x0)),
      y0: Math.max(4, Math.min(pgH - 4 - fh, bestY.y0)),
      guides,
    };
  }

  function renderSnapGuides(guides, pgW, pgH) {
    el.snapGuidesLayer.innerHTML = "";
    for (const g of guides) {
      if (g.axis === "x") {
        el.snapGuidesLayer.appendChild(
          createSvgEl("line", {
            x1: g.pos,
            y1: 0,
            x2: g.pos,
            y2: pgH,
            stroke: "#ff4d6d",
            "stroke-width": 1,
            "stroke-dasharray": "4 3",
          })
        );
        const txt = createSvgEl("text", {
          x: Math.min(pgW - 44, g.pos + 4),
          y: 14,
          fill: "#ff4d6d",
          "font-size": 9,
          "font-weight": "700",
        });
        txt.textContent = g.label;
        el.snapGuidesLayer.appendChild(txt);
      } else {
        el.snapGuidesLayer.appendChild(
          createSvgEl("line", {
            x1: 0,
            y1: g.pos,
            x2: pgW,
            y2: g.pos,
            stroke: "#ff4d6d",
            "stroke-width": 1,
            "stroke-dasharray": "4 3",
          })
        );
        const txt = createSvgEl("text", {
          x: 6,
          y: Math.max(11, g.pos - 3),
          fill: "#ff4d6d",
          "font-size": 9,
          "font-weight": "700",
        });
        txt.textContent = g.label;
        el.snapGuidesLayer.appendChild(txt);
      }
    }
  }

  function startFieldDrag(field, startEvent) {
    const pg = currentPageObj();
    if (!pg) return;
    isDraggingField = true;
    hideSelectionQuickBar();
    closeWysiwygEditor();
    setActiveFieldHighlight(field.id, false, true);

    const s = state.zoom;
    const [origX0, origY0, origX1, origY1] = field.bbox;
    const startClientX = startEvent.clientX;
    const startClientY = startEvent.clientY;

    // Create translucent live ghost text element matching original styling
    const ghost = document.createElement("div");
    ghost.className = "field-drag-ghost";
    ghost.textContent = field.text;
    ghost.style.left = `${origX0 * s}px`;
    ghost.style.top = `${origY0 * s}px`;
    ghost.style.fontSize = `${field.font_size * s}px`;
    ghost.style.fontWeight = field.is_bold ? "700" : "400";
    ghost.style.fontStyle = field.is_italic ? "italic" : "normal";
    ghost.style.fontFamily = cssFontForStyle(field.font_style);
    ghost.style.color = field.color || "#161922";
    ghost.style.backgroundColor = field.bg_color || "#ffffff";
    el.pageWrapper.appendChild(ghost);

    // Dim original position spans while dragging
    el.textBlocksLayer.querySelectorAll(`.pdf-text-seg[data-field-id="${field.id}"]`).forEach((n) => {
      n.classList.add("editing");
    });

    let snappedX0 = origX0;
    let snappedY0 = origY0;
    let movedEnough = false;

    const onMove = (me) => {
      let dxPt = (me.clientX - startClientX) / s;
      let dyPt = (me.clientY - startClientY) / s;
      if (Math.hypot(dxPt, dyPt) > 1.5) movedEnough = true;
      if (me.shiftKey) {
        if (Math.abs(dxPt) >= Math.abs(dyPt)) dyPt = 0;
        else dxPt = 0;
      }
      const snap = computeMagneticSnap(
        field,
        origX0 + dxPt,
        origY0 + dyPt,
        pg.width,
        pg.height,
        me.metaKey || me.ctrlKey
      );
      snappedX0 = snap.x0;
      snappedY0 = snap.y0;
      ghost.style.left = `${snappedX0 * s}px`;
      ghost.style.top = `${snappedY0 * s}px`;
      renderSnapGuides(snap.guides, pg.width, pg.height);
    };

    const onUp = async () => {
      window.removeEventListener("mousemove", onMove);
      window.removeEventListener("mouseup", onUp);
      isDraggingField = false;
      ghost.remove();
      el.snapGuidesLayer.innerHTML = "";
      el.textBlocksLayer.querySelectorAll(`.pdf-text-seg[data-field-id="${field.id}"]`).forEach((n) => {
        n.classList.remove("editing");
      });

      if (!movedEnough) return;
      const dx = snappedX0 - origX0;
      const dy = snappedY0 - origY0;
      if (Math.abs(dx) > 0.2 || Math.abs(dy) > 0.2) {
        await commitFieldUpdate(
          field.id,
          {
            offset_x: Number(((field.offset_x || 0) + dx).toFixed(2)),
            offset_y: Number(((field.offset_y || 0) + dy).toFixed(2)),
          },
          false
        );
        showToast("Moved and snapped to guide");
      }
    };

    window.addEventListener("mousemove", onMove);
    window.addEventListener("mouseup", onUp);
  }

  function findSegByNode(node) {
    let cur = node;
    while (cur && cur !== el.textBlocksLayer) {
      if (cur.nodeType === 1 && cur.classList?.contains("pdf-text-seg")) {
        return cur;
      }
      cur = cur.parentNode;
    }
    return null;
  }

  function getCaretOffsetInSpan(span, clientX, clientY) {
    let range = null;
    if (document.caretRangeFromPoint) {
      range = document.caretRangeFromPoint(clientX, clientY);
    } else if (document.caretPositionFromPoint) {
      const pos = document.caretPositionFromPoint(clientX, clientY);
      if (pos) {
        range = document.createRange();
        range.setStart(pos.offsetNode, pos.offset);
      }
    }
    if (range && span.contains(range.startContainer)) {
      return range.startOffset;
    }
    return span.textContent.length;
  }

  function wordRangeAt(text, offset) {
    if (!text) return [0, 0];
    let s = Math.max(0, Math.min(text.length, offset));
    let e = s;
    const isWord = (ch) => /[\w\u4e00-\u9fff.-]/.test(ch);
    while (s > 0 && isWord(text[s - 1])) s--;
    while (e < text.length && isWord(text[e])) e++;
    if (s === e) return [0, text.length];
    return [s, e];
  }

  function getSpanTextOffset(field, span) {
    const li = parseInt(span.dataset.lineIdx || "0", 10) || 0;
    if (li === 0 || !field.lines || field.lines.length <= 1) return 0;
    let pos = 0;
    for (let i = 0; i < li && i < field.lines.length; i++) {
      const idx = field.text.indexOf(field.lines[i], pos);
      pos = idx >= 0 ? idx + field.lines[i].length : pos + field.lines[i].length;
    }
    const curLine = field.lines[li] || "";
    const curIdx = curLine ? field.text.indexOf(curLine, pos) : pos;
    return curIdx >= 0 ? curIdx : pos;
  }

  let suppressNextLayerClick = false;
  el.textBlocksLayer.addEventListener("mouseup", (e) => {
    if (state.tool !== "edit-text" || state.editingField) return;
    const sel = window.getSelection();
    if (!sel) return;

    if (!sel.isCollapsed && sel.toString().length > 0 && sel.rangeCount > 0) {
      const range = sel.getRangeAt(0);
      const startSpan = findSegByNode(range.startContainer);
      const endSpan = findSegByNode(range.endContainer);
      if (startSpan && endSpan && startSpan === endSpan) {
        const field = state.fields.find((b) => b.id === startSpan.dataset.fieldId);
        if (!field) return;
        const baseOff = getSpanTextOffset(field, startSpan);
        const lo = baseOff + Math.min(range.startOffset, range.endOffset);
        const hi = baseOff + Math.max(range.startOffset, range.endOffset);
        if (hi > lo) {
          suppressNextLayerClick = true;
          setActiveFieldHighlight(field.id, false, true);
          state.activeSelection = {
            seg: field,
            start: lo,
            end: hi,
            text: field.text.slice(lo, hi),
          };
          const rRect = range.getBoundingClientRect();
          const pRect = el.pageWrapper.getBoundingClientRect();
          el.selectionQuickBar.style.left = `${Math.max(110, Math.min(pRect.width - 110, rRect.left - pRect.left + rRect.width / 2))}px`;
          el.selectionQuickBar.style.top = `${Math.max(36, rRect.top - pRect.top - 8)}px`;
          el.selectionQuickBar.hidden = false;
          return;
        }
      } else if (startSpan || endSpan) {
        suppressNextLayerClick = true;
        state.activeSelection = { seg: null, start: 0, end: 0, text: sel.toString() };
        const rRect = range.getBoundingClientRect();
        const pRect = el.pageWrapper.getBoundingClientRect();
        el.selectionQuickBar.style.left = `${Math.max(110, Math.min(pRect.width - 110, rRect.left - pRect.left + rRect.width / 2))}px`;
        el.selectionQuickBar.style.top = `${Math.max(36, rRect.top - pRect.top - 8)}px`;
        el.selectionQuickBar.hidden = false;
        return;
      }
    }

    hideSelectionQuickBar();
    const clickedSpan = findSegByNode(e.target);
    if (clickedSpan) {
      const field = state.fields.find((b) => b.id === clickedSpan.dataset.fieldId);
      if (field) {
        setActiveFieldHighlight(field.id, false, true);
        openWysiwygEditor(field, [0, (field.text || "").length]);
      }
    }
  });

  el.textBlocksLayer.addEventListener("dblclick", (e) => {
    if (state.tool !== "edit-text") return;
    const clickedSpan = findSegByNode(e.target);
    if (!clickedSpan) return;
    const field = state.fields.find((b) => b.id === clickedSpan.dataset.fieldId);
    if (!field) return;
    const caret = getSpanTextOffset(field, clickedSpan) + getCaretOffsetInSpan(clickedSpan, e.clientX, e.clientY);
    const [ws, we] = wordRangeAt(field.text, caret);
    hideSelectionQuickBar();
    openWysiwygEditor(field, [ws, we]);
  });

  function syncWysiwygVisualStyle() {
    if (!state.editingField) return;
    const s = state.zoom;
    const fsize = Math.max(5, parseFloat(el.wbFontSize.value) || state.editingField.font_size || 12);
    const ff = el.wbFontFamily.value === "auto" ? state.editingField.font_style : el.wbFontFamily.value;
    const isBold = el.wbBold.classList.contains("active");
    const isItalic = el.wbItalic.classList.contains("active");

    el.wysiwygInput.style.fontSize = `${fsize * s}px`;
    el.wysiwygInput.style.fontFamily = cssFontForStyle(ff);
    el.wysiwygInput.style.fontWeight = isBold ? "700" : "400";
    el.wysiwygInput.style.fontStyle = isItalic ? "italic" : "normal";
    el.wysiwygInput.style.color = el.wbTextColor.value || "#161922";
    el.wysiwygInput.style.backgroundColor = el.wbBgColor.value || "#ffffff";
    el.wysiwygInput.style.textAlign = el.wbAlign.value || "left";
    autoResizeWysiwyg();
  }

  function autoResizeWysiwyg() {
    if (!state.editingField) return;
    const s = state.zoom;
    const [x0, y0, x1, y1] = state.editingField.bbox;
    const minW = Math.max(48, (x1 - x0) * s + 18);
    const minH = Math.max(18, (y1 - y0) * s + 4);
    const inp = el.wysiwygInput;

    const ctx = autoResizeWysiwyg._ctx || (autoResizeWysiwyg._ctx = document.createElement("canvas").getContext("2d"));
    const cs = getComputedStyle(inp);
    ctx.font = `${cs.fontStyle} ${cs.fontWeight} ${cs.fontSize} ${cs.fontFamily}`;
    const lines = (inp.value || " ").split("\n");
    let maxLineW = 0;
    for (const ln of lines) {
      maxLineW = Math.max(maxLineW, ctx.measureText(ln).width);
    }
    const maxAvailW =
      el.wbAlign.value === "right"
        ? Math.max(120, x1 * s - 8)
        : Math.max(120, el.pageWrapper.clientWidth - x0 * s - 8);
    const boxW = Math.min(maxAvailW, Math.max(minW, maxLineW + 18));
    inp.style.width = `${boxW}px`;
    if (el.wbAlign.value === "right") {
      el.wysiwygEditor.style.left = `${Math.max(4, x1 * s - boxW)}px`;
    } else {
      el.wysiwygEditor.style.left = `${x0 * s}px`;
    }
    inp.style.height = "auto";
    inp.style.height = `${Math.max(minH, inp.scrollHeight)}px`;
  }

  function openWysiwygEditor(field, selRange = null) {
    hideSelectionQuickBar();
    window.getSelection()?.removeAllRanges();
    el.textBlocksLayer.querySelectorAll(".pdf-text-seg.editing").forEach((n) => n.classList.remove("editing"));
    el.textBlocksLayer.querySelectorAll(`.pdf-text-seg[data-field-id="${field.id}"]`).forEach((n) => n.classList.add("editing"));

    state.editingField = field;
    setActiveFieldHighlight(field.id, false, true);
    const s = state.zoom;
    const [x0, y0] = field.bbox;

    el.wysiwygEditor.style.left = `${x0 * s}px`;
    el.wysiwygEditor.style.top = `${Math.max(0, y0 * s - 2)}px`;

    el.wysiwygInput.value = field.text || "";
    syncFormatBarForField(field);

    el.wysiwygEditor.hidden = false;
    syncWysiwygVisualStyle();
    el.wysiwygInput.focus();
    if (selRange && Array.isArray(selRange)) {
      el.wysiwygInput.setSelectionRange(selRange[0], selRange[1]);
    }
  }

  function closeWysiwygEditor() {
    el.wysiwygEditor.hidden = true;
    state.editingField = null;
    if (!state.activeFieldId) {
      syncFormatBarForField(null);
    }
    el.textBlocksLayer.querySelectorAll(".pdf-text-seg.editing").forEach((n) => n.classList.remove("editing"));
  }

  async function submitWysiwygEdit(newTextValue) {
    if (!state.editingField) return;
    const field = state.editingField;
    const updates = {
      text: newTextValue,
      font_size: parseFloat(el.wbFontSize.value) || field.font_size || 12,
      color: el.wbTextColor.value || "#161922",
      font_family: el.wbFontFamily.value || "auto",
      bold: el.wbBold.classList.contains("active"),
      italic: el.wbItalic.classList.contains("active"),
      align: el.wbAlign.value || "left",
      bg_color: el.wbBgColor.value || "#ffffff",
    };
    closeWysiwygEditor();
    await commitFieldUpdate(field.id, updates, false);
    showToast(newTextValue.trim() ? "Saved with auto-reflow alignment" : "Field erased");
  }

  // Search Highlights & Vector Overlays
  function renderSearchHighlights() {
    el.searchHighlightsLayer.innerHTML = "";
    const hits = state.searchHits[state.currentPage] || [];
    const s = state.zoom;
    for (const [x0, y0, x1, y1] of hits) {
      const box = document.createElement("div");
      box.className = "search-hit";
      box.style.left = `${x0 * s}px`;
      box.style.top = `${y0 * s}px`;
      box.style.width = `${Math.max(4, (x1 - x0) * s)}px`;
      box.style.height = `${Math.max(4, (y1 - y0) * s)}px`;
      el.searchHighlightsLayer.appendChild(box);
    }
  }

  function createSvgEl(tag, attrs = {}) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [k, v] of Object.entries(attrs)) {
      node.setAttribute(k, String(v));
    }
    return node;
  }

  function renderOverlays() {
    const pg = currentPageObj();
    if (!pg) return;
    const items = currentPageOverlays();
    const s = state.zoom;

    el.drawSvgLayer.innerHTML = "";
    el.overlayItemsLayer.innerHTML = "";

    const defs = createSvgEl("defs");
    el.drawSvgLayer.appendChild(defs);

    items.forEach((item) => {
      if (item.type === "redact") {
        el.drawSvgLayer.appendChild(
          createSvgEl("rect", {
            x: item.x,
            y: item.y,
            width: item.w,
            height: item.h,
            fill: item.fillColor || "#ffffff",
          })
        );
      } else if (item.type === "highlight") {
        el.drawSvgLayer.appendChild(
          createSvgEl("rect", {
            x: item.x,
            y: item.y,
            width: item.w,
            height: item.h,
            fill: item.color || "#ffe600",
            "fill-opacity": item.opacity ?? 0.35,
          })
        );
      } else if (item.type === "rect") {
        el.drawSvgLayer.appendChild(
          createSvgEl("rect", {
            x: item.x,
            y: item.y,
            width: item.w,
            height: item.h,
            stroke: item.color || "#e06c4e",
            "stroke-width": item.strokeWidth || 2,
            fill: item.fillColor && item.fillColor !== "transparent" ? item.fillColor : "none",
            "fill-opacity": item.fillColor && item.fillColor !== "transparent" ? 0.25 : 0,
            "stroke-opacity": item.opacity ?? 1,
          })
        );
      } else if (item.type === "ellipse") {
        el.drawSvgLayer.appendChild(
          createSvgEl("ellipse", {
            cx: item.x + item.w / 2,
            cy: item.y + item.h / 2,
            rx: item.w / 2,
            ry: item.h / 2,
            stroke: item.color || "#e06c4e",
            "stroke-width": item.strokeWidth || 2,
            fill: item.fillColor && item.fillColor !== "transparent" ? item.fillColor : "none",
            "fill-opacity": item.fillColor && item.fillColor !== "transparent" ? 0.25 : 0,
            "stroke-opacity": item.opacity ?? 1,
          })
        );
      } else if (item.type === "line" || item.type === "arrow") {
        const lineAttrs = {
          x1: item.x1,
          y1: item.y1,
          x2: item.x2,
          y2: item.y2,
          stroke: item.color || "#dc2626",
          "stroke-width": item.strokeWidth || 2.5,
          "stroke-linecap": "round",
          "stroke-opacity": item.opacity ?? 1,
        };
        if (item.type === "arrow") {
          const mid = `arr_${item.id}`;
          const marker = createSvgEl("marker", {
            id: mid,
            markerWidth: 8,
            markerHeight: 8,
            refX: 6.5,
            refY: 3.5,
            orient: "auto",
          });
          marker.appendChild(
            createSvgEl("polygon", {
              points: "0 0, 7 3.5, 0 7",
              fill: item.color || "#dc2626",
            })
          );
          defs.appendChild(marker);
          lineAttrs["marker-end"] = `url(#${mid})`;
        }
        el.drawSvgLayer.appendChild(createSvgEl("line", lineAttrs));
      } else if (item.type === "path" && item.points?.length) {
        const ptStr = item.points.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ");
        el.drawSvgLayer.appendChild(
          createSvgEl("polyline", {
            points: ptStr,
            fill: "none",
            stroke: item.color || "#161922",
            "stroke-width": item.strokeWidth || 2.5,
            "stroke-linecap": "round",
            "stroke-linejoin": "round",
            "stroke-opacity": item.opacity ?? 1,
          })
        );
      }

      const box = document.createElement("div");
      box.className = "overlay-item" + (item.id === state.selectedId ? " selected" : "");
      box.style.left = `${item.x * s}px`;
      box.style.top = `${item.y * s}px`;
      box.style.width = `${Math.max(10, item.w * s)}px`;
      box.style.height = `${Math.max(10, item.h * s)}px`;

      if (item.type === "text") {
        if (item.bgColor && item.bgColor !== "transparent") {
          box.style.backgroundColor = item.bgColor;
        }
        if (state.editingTextOverlayId === item.id) {
          const ta = document.createElement("textarea");
          ta.className = "overlay-inline-textarea";
          ta.value = item.text || "";
          ta.style.fontSize = `${(item.fontSize || 14) * s}px`;
          ta.style.color = item.color || "#161922";
          ta.style.fontWeight = item.bold ? "700" : "400";
          ta.style.textAlign = item.align || "left";
          ta.style.fontFamily = cssFontForStyle(item.fontFamily);
          ta.addEventListener("mousedown", (ev) => ev.stopPropagation());
          ta.addEventListener("blur", () => {
            item.text = ta.value;
            state.editingTextOverlayId = null;
            renderOverlays();
            renderInspector();
          });
          box.appendChild(ta);
          setTimeout(() => ta.focus(), 0);
        } else {
          const div = document.createElement("div");
          div.className = "overlay-text-content";
          div.textContent = item.text || "Double-click to type";
          div.style.fontSize = `${(item.fontSize || 14) * s}px`;
          div.style.color = item.color || "#161922";
          div.style.fontWeight = item.bold ? "700" : "400";
          div.style.textAlign = item.align || "left";
          div.style.fontFamily = cssFontForStyle(item.fontFamily);
          box.appendChild(div);
          box.addEventListener("dblclick", (ev) => {
            ev.stopPropagation();
            pushLocalUndo();
            state.selectedId = item.id;
            state.editingTextOverlayId = item.id;
            renderOverlays();
          });
        }
      } else if (item.type === "image" || item.type === "stamp" || item.type === "signature") {
        const img = document.createElement("img");
        img.src = item.dataUrl;
        img.draggable = false;
        img.style.width = "100%";
        img.style.height = "100%";
        img.style.display = "block";
        box.appendChild(img);
      }

      box.addEventListener("mousedown", (e) => {
        if (state.tool !== "select") return;
        e.stopPropagation();
        state.selectedId = item.id;
        renderOverlays();
        renderInspector();

        const startX = e.clientX;
        const startY = e.clientY;
        const orig = JSON.parse(JSON.stringify(item));
        let moved = false;

        const onMove = (me) => {
          const dx = (me.clientX - startX) / state.zoom;
          const dy = (me.clientY - startY) / state.zoom;
          if (!moved && (Math.abs(dx) > 1 || Math.abs(dy) > 1)) {
            pushLocalUndo();
            moved = true;
          }
          if (!moved) return;
          item.x = orig.x + dx;
          item.y = orig.y + dy;
          if (item.type === "line" || item.type === "arrow") {
            item.x1 = orig.x1 + dx;
            item.y1 = orig.y1 + dy;
            item.x2 = orig.x2 + dx;
            item.y2 = orig.y2 + dy;
          } else if (item.type === "path" && orig.points) {
            item.points = orig.points.map((pt) => [pt[0] + dx, pt[1] + dy]);
          }
          renderOverlays();
        };
        const onUp = () => {
          window.removeEventListener("mousemove", onMove);
          window.removeEventListener("mouseup", onUp);
        };
        window.addEventListener("mousemove", onMove);
        window.addEventListener("mouseup", onUp);
      });

      if (item.id === state.selectedId && item.type !== "path") {
        const handle = document.createElement("div");
        handle.className = "resize-handle";
        handle.addEventListener("mousedown", (e) => {
          e.stopPropagation();
          pushLocalUndo();
          const startX = e.clientX;
          const startY = e.clientY;
          const orig = JSON.parse(JSON.stringify(item));
          const keepAspect = item.type === "image" || item.type === "stamp" || item.type === "signature";

          const onMove = (me) => {
            const dx = (me.clientX - startX) / state.zoom;
            const dy = (me.clientY - startY) / state.zoom;
            if (item.type === "line" || item.type === "arrow") {
              item.x2 = orig.x2 + dx;
              item.y2 = orig.y2 + dy;
              item.x = Math.min(item.x1, item.x2);
              item.y = Math.min(item.y1, item.y2);
              item.w = Math.max(8, Math.abs(item.x2 - item.x1));
              item.h = Math.max(8, Math.abs(item.y2 - item.y1));
            } else {
              const nw = Math.max(18, orig.w + dx);
              const nh = keepAspect ? nw * (orig.h / Math.max(1, orig.w)) : Math.max(16, orig.h + dy);
              item.w = nw;
              item.h = nh;
            }
            renderOverlays();
          };
          const onUp = () => {
            window.removeEventListener("mousemove", onMove);
            window.removeEventListener("mouseup", onUp);
          };
          window.addEventListener("mousemove", onMove);
          window.addEventListener("mouseup", onUp);
        });
        box.appendChild(handle);
      }

      el.overlayItemsLayer.appendChild(box);
    });

    updateToolbarButtons();
  }

  // Canvas Interaction for Draw / Shapes / New Text / Highlight / Redact
  let previewSvgNode = null;
  el.interactionLayer.addEventListener("mousedown", (e) => {
    const pg = currentPageObj();
    if (!pg) return;
    const rect = el.pageWrapper.getBoundingClientRect();
    const startPtX = (e.clientX - rect.left) / state.zoom;
    const startPtY = (e.clientY - rect.top) / state.zoom;
    const tool = state.tool;

    if (tool === "draw") {
      const pts = [[startPtX, startPtY]];
      previewSvgNode = createSvgEl("polyline", {
        points: `${startPtX},${startPtY}`,
        fill: "none",
        stroke: state.toolConfig.drawColor,
        "stroke-width": state.toolConfig.drawWidth,
        "stroke-linecap": "round",
        "stroke-linejoin": "round",
      });
      el.drawSvgLayer.appendChild(previewSvgNode);

      const onMove = (me) => {
        const px = (me.clientX - rect.left) / state.zoom;
        const py = (me.clientY - rect.top) / state.zoom;
        pts.push([px, py]);
        previewSvgNode.setAttribute(
          "points",
          pts.map((p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`).join(" ")
        );
      };
      const onUp = () => {
        window.removeEventListener("mousemove", onMove);
        window.removeEventListener("mouseup", onUp);
        previewSvgNode?.remove();
        previewSvgNode = null;
        if (pts.length >= 2) {
          pushLocalUndo();
          const xs = pts.map((p) => p[0]);
          const ys = pts.map((p) => p[1]);
          const minX = Math.min(...xs);
          const minY = Math.min(...ys);
          const maxX = Math.max(...xs);
          const maxY = Math.max(...ys);
          currentPageOverlays().push({
            id: uid(),
            type: "path",
            x: minX - 2,
            y: minY - 2,
            w: Math.max(12, maxX - minX + 4),
            h: Math.max(12, maxY - minY + 4),
            points: pts,
            color: state.toolConfig.drawColor,
            strokeWidth: state.toolConfig.drawWidth,
            opacity: 1,
          });
          renderOverlays();
        }
      };
      window.addEventListener("mousemove", onMove);
      window.addEventListener("mouseup", onUp);
      return;
    }

    if (["text", "redact", "highlight", "shape"].includes(tool)) {
      const actualType = tool === "shape" ? state.shapeKind : tool;
      let curX = startPtX;
      let curY = startPtY;

      if (actualType === "line" || actualType === "arrow") {
        previewSvgNode = createSvgEl("line", {
          x1: startPtX,
          y1: startPtY,
          x2: startPtX,
          y2: startPtY,
          stroke: state.toolConfig.shapeColor,
          "stroke-width": state.toolConfig.shapeWidth,
          "stroke-dasharray": "4 3",
        });
      } else {
        previewSvgNode = createSvgEl("rect", {
          x: startPtX,
          y: startPtY,
          width: 1,
          height: 1,
          fill: actualType === "highlight" ? state.toolConfig.highlightColor : "rgba(224,108,78,0.1)",
          "fill-opacity": actualType === "highlight" ? 0.35 : 1,
          stroke: "#e06c4e",
          "stroke-width": 1,
          "stroke-dasharray": "4 3",
        });
      }
      el.drawSvgLayer.appendChild(previewSvgNode);

      const onMove = (me) => {
        curX = Math.max(0, Math.min(pg.width, (me.clientX - rect.left) / state.zoom));
        curY = Math.max(0, Math.min(pg.height, (me.clientY - rect.top) / state.zoom));
        if (actualType === "line" || actualType === "arrow") {
          previewSvgNode.setAttribute("x2", String(curX));
          previewSvgNode.setAttribute("y2", String(curY));
        } else {
          previewSvgNode.setAttribute("x", String(Math.min(startPtX, curX)));
          previewSvgNode.setAttribute("y", String(Math.min(startPtY, curY)));
          previewSvgNode.setAttribute("width", String(Math.abs(curX - startPtX)));
          previewSvgNode.setAttribute("height", String(Math.abs(curY - startPtY)));
        }
      };

      const onUp = () => {
        window.removeEventListener("mousemove", onMove);
        window.removeEventListener("mouseup", onUp);
        previewSvgNode?.remove();
        previewSvgNode = null;

        const dx = curX - startPtX;
        const dy = curY - startPtY;
        const dist = Math.hypot(dx, dy);

        if (tool === "text") {
          pushLocalUndo();
          const w = dist > 16 ? Math.max(80, Math.abs(dx)) : 190;
          const h = dist > 16 ? Math.max(28, Math.abs(dy)) : 44;
          const x = dist > 16 ? Math.min(startPtX, curX) : startPtX;
          const y = dist > 16 ? Math.min(startPtY, curY) : startPtY;
          const item = {
            id: uid(),
            type: "text",
            x,
            y,
            w,
            h,
            text: "",
            fontSize: state.toolConfig.textFontSize,
            fontFamily: state.toolConfig.textFontFamily,
            color: state.toolConfig.textColor,
            bgColor: state.toolConfig.textBgColor,
            bold: state.toolConfig.textBold,
            align: state.toolConfig.textAlign,
          };
          currentPageOverlays().push(item);
          state.selectedId = item.id;
          state.editingTextOverlayId = item.id;
          setTool("select");
          renderOverlays();
          renderInspector();
          return;
        }

        if (dist < 6) return;

        pushLocalUndo();
        const x = Math.min(startPtX, curX);
        const y = Math.min(startPtY, curY);
        const w = Math.max(8, Math.abs(dx));
        const h = Math.max(8, Math.abs(dy));

        let item;
        if (actualType === "redact") {
          item = { id: uid(), type: "redact", x, y, w, h, fillColor: state.toolConfig.redactColor };
        } else if (actualType === "highlight") {
          item = {
            id: uid(),
            type: "highlight",
            x,
            y,
            w,
            h,
            color: state.toolConfig.highlightColor,
            opacity: state.toolConfig.highlightOpacity,
          };
        } else if (actualType === "line" || actualType === "arrow") {
          item = {
            id: uid(),
            type: actualType,
            x,
            y,
            w,
            h,
            x1: startPtX,
            y1: startPtY,
            x2: curX,
            y2: curY,
            color: state.toolConfig.shapeColor,
            strokeWidth: state.toolConfig.shapeWidth,
            opacity: 1,
          };
        } else {
          item = {
            id: uid(),
            type: actualType,
            x,
            y,
            w,
            h,
            color: state.toolConfig.shapeColor,
            fillColor: state.toolConfig.shapeFill,
            strokeWidth: state.toolConfig.shapeWidth,
            opacity: 1,
          };
        }
        currentPageOverlays().push(item);
        state.selectedId = item.id;
        renderOverlays();
        renderInspector();
      };
      window.addEventListener("mousemove", onMove);
      window.addEventListener("mouseup", onUp);
    }
  });

  el.pageWrapper.addEventListener("mousedown", (e) => {
    if (state.tool === "select" && (e.target === el.pageWrapper || e.target === el.overlayItemsLayer)) {
      state.selectedId = null;
      state.editingTextOverlayId = null;
      renderOverlays();
      renderInspector();
    }
  });

  function setTool(toolName) {
    state.tool = toolName;
    document.querySelectorAll(".tool-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.tool === toolName);
    });
    el.pageWrapper.classList.toggle("tool-edit-text", toolName === "edit-text");
    if (toolName !== "edit-text") {
      hideSelectionQuickBar();
      closeWysiwygEditor();
    }
    el.textBlocksLayer.hidden = toolName !== "edit-text";
    if (toolName === "edit-text" && state.doc.has_doc) {
      renderPaperFieldBoxes();
    }
    updateInteractionLayerClass();
    renderInspector();

    const hints = {
      select: "Move / Select mode · Drag or resize added annotations, or press Delete to remove",
      "edit-text": "Edit Text mode · Edit in the left sidebar or click any box on the page",
      text: "Text tool · Click or drag on the page to add a new text box",
      redact: "Whiteout tool · Drag a rectangle to cover existing content",
      highlight: "Highlight tool · Drag across content to highlight it",
      draw: "Freehand tool · Hold and drag to draw on the page",
      shape: "Shapes tool · Pick a shape type, then drag on the page",
      signature: "Signature tool · Draw a new signature or place a saved one",
      stamp: "Stamp tool · Pick a preset or enter custom text to stamp the page",
    };
    setStatus(hints[toolName] || "Ready");
  }

  function placeImageOverlay(dataUrl, natW, natH, typeName = "image") {
    const pg = currentPageObj();
    if (!pg) return;
    pushLocalUndo();
    const maxW = pg.width * 0.36;
    const scale = Math.min(1, maxW / Math.max(1, natW));
    const w = Math.max(40, natW * scale);
    const h = Math.max(24, natH * scale);
    const item = {
      id: uid(),
      type: typeName,
      x: (pg.width - w) / 2,
      y: (pg.height - h) / 2,
      w,
      h,
      dataUrl,
    };
    currentPageOverlays().push(item);
    state.selectedId = item.id;
    setTool("select");
    renderOverlays();
    renderInspector();
  }

  function makeStampDataUrl(text, colorHex) {
    const canvas = document.createElement("canvas");
    const scale = 3;
    const w = 220;
    const h = 84;
    canvas.width = w * scale;
    canvas.height = h * scale;
    const ctx = canvas.getContext("2d");
    ctx.scale(scale, scale);
    ctx.strokeStyle = colorHex;
    ctx.fillStyle = colorHex;
    ctx.lineWidth = 4;
    ctx.strokeRect(6, 6, w - 12, h - 12);
    ctx.lineWidth = 1.2;
    ctx.strokeRect(11, 11, w - 22, h - 22);
    ctx.font = '700 26px "Inter", "Liberation Sans", "Arial", "PingFang SC", "Microsoft YaHei", sans-serif';
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text || "APPROVED", w / 2, h / 2 + 2, w - 34);
    return { dataUrl: canvas.toDataURL("image/png"), w: 132, h: 50 };
  }

  function findSelectedItem() {
    if (!state.selectedId) return null;
    return currentPageOverlays().find((x) => x.id === state.selectedId) || null;
  }

  function deleteSelectedItem() {
    if (!state.selectedId) return;
    const list = currentPageOverlays();
    const idx = list.findIndex((x) => x.id === state.selectedId);
    if (idx !== -1) {
      pushLocalUndo();
      list.splice(idx, 1);
      state.selectedId = null;
      state.editingTextOverlayId = null;
      renderOverlays();
      renderInspector();
    }
  }

  function renderInspector() {
    const selected = findSelectedItem();
    const box = el.inspectorBody;
    box.innerHTML = "";

    if (selected) {
      const h = document.createElement("h3");
      h.textContent = "Selected Annotation";
      box.appendChild(h);

      if (selected.type === "text") {
        box.appendChild(
          makeField("Text Content", "textarea", selected.text, (v) => {
            selected.text = v;
            renderOverlays();
          })
        );
        const row1 = document.createElement("div");
        row1.className = "field-row";
        row1.appendChild(
          makeNumberField("Font Size (pt)", selected.fontSize || 14, 8, 96, 1, (v) => {
            selected.fontSize = v;
            renderOverlays();
          })
        );
        row1.appendChild(
          makeSelectField(
            "Font",
            selected.fontFamily || "sans",
            [
              ["sans", "Sans-serif"],
              ["serif", "Serif"],
            ],
            (v) => {
              selected.fontFamily = v;
              renderOverlays();
            }
          )
        );
        box.appendChild(row1);
        box.appendChild(
          makeColorField("Text Color", selected.color || "#161922", (v) => {
            selected.color = v;
            renderOverlays();
          })
        );
        box.appendChild(
          makeCheckboxField("Bold Text", !!selected.bold, (v) => {
            selected.bold = v;
            renderOverlays();
          })
        );
        box.appendChild(
          makeCheckboxField("White Background Box", selected.bgColor === "#ffffff", (v) => {
            selected.bgColor = v ? "#ffffff" : "transparent";
            renderOverlays();
          })
        );
      } else if (["highlight", "rect", "ellipse", "line", "arrow", "path"].includes(selected.type)) {
        box.appendChild(
          makeColorField("Primary Color", selected.color || "#e06c4e", (v) => {
            selected.color = v;
            renderOverlays();
          })
        );
        if (selected.type !== "highlight") {
          box.appendChild(
            makeNumberField("Stroke Width (pt)", selected.strokeWidth || 2.2, 0.5, 16, 0.5, (v) => {
              selected.strokeWidth = v;
              renderOverlays();
            })
          );
        }
        box.appendChild(
          makeRangeField("Opacity", selected.opacity ?? 1, 0.1, 1, 0.05, (v) => {
            selected.opacity = v;
            renderOverlays();
          })
        );
      } else if (selected.type === "redact") {
        box.appendChild(
          makeColorField("Cover Color", selected.fillColor || "#ffffff", (v) => {
            selected.fillColor = v;
            renderOverlays();
          })
        );
      } else {
        const note = document.createElement("p");
        note.className = "muted-note";
        note.textContent = "Drag on the page to move, or drag the bottom-right corner to resize.";
        box.appendChild(note);
      }

      const delBtn = document.createElement("button");
      delBtn.className = "btn btn-danger-ghost btn-block";
      delBtn.textContent = "Delete Annotation";
      delBtn.onclick = deleteSelectedItem;
      box.appendChild(delBtn);
      return;
    }

    const t = state.tool;
    const h = document.createElement("h3");
    if (t === "text") {
      h.textContent = "Add Text Settings";
      box.appendChild(h);
      box.appendChild(makeNumberField("Font Size (pt)", state.toolConfig.textFontSize, 8, 72, 1, (v) => (state.toolConfig.textFontSize = v)));
      box.appendChild(
        makeSelectField("Font", state.toolConfig.textFontFamily, [["sans", "Sans-serif"], ["serif", "Serif"]], (v) => (state.toolConfig.textFontFamily = v))
      );
      box.appendChild(makeColorField("Color", state.toolConfig.textColor, (v) => (state.toolConfig.textColor = v)));
      box.appendChild(makeCheckboxField("White Background", state.toolConfig.textBgColor === "#ffffff", (v) => (state.toolConfig.textBgColor = v ? "#ffffff" : "transparent")));
    } else if (t === "redact") {
      h.textContent = "Whiteout Settings";
      box.appendChild(h);
      box.appendChild(makeColorField("Fill Color", state.toolConfig.redactColor, (v) => (state.toolConfig.redactColor = v)));
    } else if (t === "highlight") {
      h.textContent = "Highlighter Settings";
      box.appendChild(h);
      box.appendChild(makeColorField("Highlight Color", state.toolConfig.highlightColor, (v) => (state.toolConfig.highlightColor = v)));
      box.appendChild(makeRangeField("Opacity", state.toolConfig.highlightOpacity, 0.15, 0.7, 0.05, (v) => (state.toolConfig.highlightOpacity = v)));
    } else if (t === "draw") {
      h.textContent = "Freehand Settings";
      box.appendChild(h);
      box.appendChild(makeColorField("Stroke Color", state.toolConfig.drawColor, (v) => (state.toolConfig.drawColor = v)));
      box.appendChild(makeNumberField("Stroke Width (pt)", state.toolConfig.drawWidth, 1, 16, 0.5, (v) => (state.toolConfig.drawWidth = v)));
    } else if (t === "shape") {
      h.textContent = "Shape Type";
      box.appendChild(h);
      const grid = document.createElement("div");
      grid.className = "pill-grid";
      [["rect", "Rectangle"], ["ellipse", "Ellipse"], ["arrow", "Arrow"], ["line", "Line"]].forEach(([k, label]) => {
        const b = document.createElement("button");
        b.className = "pill-btn" + (state.shapeKind === k ? " active" : "");
        b.textContent = label;
        b.onclick = () => {
          state.shapeKind = k;
          renderInspector();
        };
        grid.appendChild(b);
      });
      box.appendChild(grid);
      box.appendChild(makeColorField("Stroke Color", state.toolConfig.shapeColor, (v) => (state.toolConfig.shapeColor = v)));
      box.appendChild(makeNumberField("Stroke Width", state.toolConfig.shapeWidth, 0.5, 14, 0.5, (v) => (state.toolConfig.shapeWidth = v)));
    } else if (t === "signature") {
      h.textContent = "Saved Signatures";
      box.appendChild(h);
      const newBtn = document.createElement("button");
      newBtn.className = "btn btn-coral btn-block";
      newBtn.textContent = "+ Draw Signature";
      newBtn.disabled = !state.doc.has_doc;
      newBtn.onclick = openSignatureModal;
      box.appendChild(newBtn);
      state.savedSignatures.forEach((sig, i) => {
        const row = document.createElement("div");
        row.className = "sig-saved-item";
        const img = document.createElement("img");
        img.src = sig.dataUrl;
        const acts = document.createElement("div");
        acts.className = "btn-group";
        const useBtn = document.createElement("button");
        useBtn.className = "btn btn-dark btn-sm";
        useBtn.textContent = "Place";
        useBtn.disabled = !state.doc.has_doc;
        useBtn.onclick = () => placeImageOverlay(sig.dataUrl, sig.w, sig.h, "signature");
        const rmBtn = document.createElement("button");
        rmBtn.className = "icon-btn";
        rmBtn.textContent = "✕";
        rmBtn.onclick = () => {
          state.savedSignatures.splice(i, 1);
          persistSavedSignatures();
          renderInspector();
        };
        acts.append(useBtn, rmBtn);
        row.append(img, acts);
        box.appendChild(row);
      });
    } else if (t === "stamp") {
      h.textContent = "Stamp";
      box.appendChild(h);
      const grid = document.createElement("div");
      grid.className = "pill-grid";
      ["APPROVED", "CONFIDENTIAL", "DRAFT", "PASSED", "VOID", "URGENT"].forEach((txt) => {
        const b = document.createElement("button");
        b.className = "pill-btn" + (state.toolConfig.stampText === txt ? " active" : "");
        b.textContent = txt;
        b.onclick = () => {
          state.toolConfig.stampText = txt;
          renderInspector();
        };
        grid.appendChild(b);
      });
      box.appendChild(grid);
      box.appendChild(makeField("Custom Text", "input", state.toolConfig.stampText, (v) => (state.toolConfig.stampText = v)));
      box.appendChild(makeColorField("Stamp Color", state.toolConfig.stampColor, (v) => (state.toolConfig.stampColor = v)));
      const placeBtn = document.createElement("button");
      placeBtn.className = "btn btn-coral btn-block";
      placeBtn.textContent = "Place Stamp on Page";
      placeBtn.disabled = !state.doc.has_doc;
      placeBtn.onclick = () => {
        const { dataUrl, w, h: sh } = makeStampDataUrl(state.toolConfig.stampText, state.toolConfig.stampColor);
        placeImageOverlay(dataUrl, w, sh, "stamp");
      };
      box.appendChild(placeBtn);
    } else {
      h.textContent = "Editing Tip";
      box.appendChild(h);
      const p = document.createElement("p");
      p.className = "muted-note";
      p.textContent = "You are in Edit Text mode. Edit in the left sidebar or click any dashed box on the page to modify text in place with automatic anti-overlap reflow.";
      box.appendChild(p);
    }
  }

  function makeField(label, kind, value, onChange) {
    const wrap = document.createElement("label");
    wrap.className = "field";
    const sp = document.createElement("span");
    sp.textContent = label;
    const inp = document.createElement(kind === "textarea" ? "textarea" : "input");
    if (kind === "textarea") inp.rows = 3;
    inp.value = value || "";
    inp.addEventListener("input", () => onChange(inp.value));
    wrap.append(sp, inp);
    return wrap;
  }

  function makeNumberField(label, value, min, max, step, onChange) {
    const wrap = document.createElement("label");
    wrap.className = "field";
    const sp = document.createElement("span");
    sp.textContent = label;
    const inp = document.createElement("input");
    inp.type = "number";
    inp.min = String(min);
    inp.max = String(max);
    inp.step = String(step);
    inp.value = String(value);
    inp.addEventListener("input", () => {
      const n = parseFloat(inp.value);
      if (!Number.isNaN(n)) onChange(n);
    });
    wrap.append(sp, inp);
    return wrap;
  }

  function makeColorField(label, value, onChange) {
    const wrap = document.createElement("label");
    wrap.className = "field";
    const sp = document.createElement("span");
    sp.textContent = label;
    const inp = document.createElement("input");
    inp.type = "color";
    inp.value = value.startsWith("#") ? value : "#161922";
    inp.addEventListener("input", () => onChange(inp.value));
    wrap.append(sp, inp);
    return wrap;
  }

  function makeRangeField(label, value, min, max, step, onChange) {
    const wrap = document.createElement("label");
    wrap.className = "field";
    const sp = document.createElement("span");
    sp.textContent = `${label} (${Math.round(value * 100)}%)`;
    const inp = document.createElement("input");
    inp.type = "range";
    inp.min = String(min);
    inp.max = String(max);
    inp.step = String(step);
    inp.value = String(value);
    inp.addEventListener("input", () => {
      const v = parseFloat(inp.value);
      sp.textContent = `${label} (${Math.round(v * 100)}%)`;
      onChange(v);
    });
    wrap.append(sp, inp);
    return wrap;
  }

  function makeSelectField(label, value, options, onChange) {
    const wrap = document.createElement("label");
    wrap.className = "field";
    const sp = document.createElement("span");
    sp.textContent = label;
    const sel = document.createElement("select");
    options.forEach(([val, txt]) => {
      const opt = document.createElement("option");
      opt.value = val;
      opt.textContent = txt;
      sel.appendChild(opt);
    });
    sel.value = value;
    sel.addEventListener("change", () => onChange(sel.value));
    wrap.append(sp, sel);
    return wrap;
  }

  function makeCheckboxField(label, checked, onChange) {
    const wrap = document.createElement("label");
    wrap.className = "checkbox-field";
    const inp = document.createElement("input");
    inp.type = "checkbox";
    inp.checked = checked;
    inp.addEventListener("change", () => onChange(inp.checked));
    const sp = document.createElement("span");
    sp.textContent = label;
    wrap.append(inp, sp);
    return wrap;
  }

  // Thumbnails & Page Management
  function renderThumbnails() {
    if (!state.doc.has_doc || !state.doc.pages.length) {
      el.thumbList.innerHTML = '<div class="empty-sidebar">No pages</div>';
      return;
    }
    el.thumbList.innerHTML = "";
    let dragSrcIdx = null;

    state.doc.pages.forEach((_, idx) => {
      const card = document.createElement("div");
      card.className = "thumb-item" + (idx === state.currentPage ? " active" : "");
      card.draggable = true;

      const img = document.createElement("img");
      img.className = "thumb-img";
      img.src = `/api/doc/page/${idx}/thumb?w=200&v=${state.renderVersion}`;

      const footer = document.createElement("div");
      footer.className = "thumb-footer";
      const num = document.createElement("span");
      num.textContent = `Page ${idx + 1}`;
      const acts = document.createElement("div");
      acts.className = "thumb-actions";

      const btnRot = document.createElement("button");
      btnRot.className = "thumb-act-btn";
      btnRot.title = "Rotate 90°";
      btnRot.textContent = "↻";
      btnRot.onclick = (e) => {
        e.stopPropagation();
        rotatePage(idx, 90);
      };

      const btnDup = document.createElement("button");
      btnDup.className = "thumb-act-btn";
      btnDup.title = "Duplicate";
      btnDup.textContent = "⧉";
      btnDup.onclick = (e) => {
        e.stopPropagation();
        duplicatePage(idx);
      };

      const btnDel = document.createElement("button");
      btnDel.className = "thumb-act-btn del";
      btnDel.title = "Delete";
      btnDel.textContent = "✕";
      btnDel.onclick = (e) => {
        e.stopPropagation();
        deletePage(idx);
      };

      acts.append(btnRot, btnDup, btnDel);
      footer.append(num, acts);
      card.append(img, footer);

      card.addEventListener("click", () => {
        if (state.currentPage !== idx) {
          goToPage(idx);
        }
      });

      card.addEventListener("dragstart", (e) => {
        dragSrcIdx = idx;
        e.dataTransfer.effectAllowed = "move";
      });
      card.addEventListener("dragover", (e) => {
        e.preventDefault();
        card.classList.add("drag-over");
      });
      card.addEventListener("dragleave", () => card.classList.remove("drag-over"));
      card.addEventListener("drop", async (e) => {
        e.preventDefault();
        card.classList.remove("drag-over");
        if (dragSrcIdx === null || dragSrcIdx === idx) return;
        const order = state.doc.pages.map((_, i) => i);
        const [moved] = order.splice(dragSrcIdx, 1);
        order.splice(idx, 0, moved);
        dragSrcIdx = null;
        try {
          await commitPendingOverlays(true);
          const res = await apiJson("/api/doc/reorder", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ order }),
          });
          state.currentPage = idx;
          applyDocState(res.doc, true);
          showToast("Page order updated");
        } catch (err) {
          showToast(err.message, true);
        }
      });

      el.thumbList.appendChild(card);
    });
  }

  function goToPage(idx) {
    if (!state.doc.has_doc) return;
    const target = Math.max(0, Math.min(state.doc.page_count - 1, idx));
    state.currentPage = target;
    state.selectedId = null;
    state.activeFieldId = null;
    updateHeaderMeta();
    updateToolbarButtons();
    if (state.drawerOpen) renderThumbnails();
    renderCurrentPage();
  }

  async function rotatePage(idx, delta) {
    try {
      await commitPendingOverlays(true);
      const res = await apiJson(`/api/doc/page/${idx}/rotate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ delta }),
      });
      applyDocState(res.doc, true);
      showToast(`Rotated page ${idx + 1}`);
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function duplicatePage(idx) {
    try {
      await commitPendingOverlays(true);
      const res = await apiJson(`/api/doc/page/${idx}/duplicate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: "{}",
      });
      state.currentPage = idx + 1;
      applyDocState(res.doc, true);
      showToast(`Duplicated page ${idx + 1}`);
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function deletePage(idx) {
    try {
      await commitPendingOverlays(true);
      const res = await apiJson(`/api/doc/page/${idx}`, { method: "DELETE" });
      if (state.currentPage >= res.doc.page_count) {
        state.currentPage = Math.max(0, res.doc.page_count - 1);
      }
      applyDocState(res.doc, true);
      showToast(`Deleted page ${idx + 1}`);
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function insertBlankPage() {
    try {
      await commitPendingOverlays(true);
      const res = await apiJson("/api/doc/page/blank", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ after_index: state.currentPage }),
      });
      state.currentPage += 1;
      applyDocState(res.doc, true);
      showToast("Inserted blank A4 page");
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function createNewBlankDoc() {
    try {
      state.overlays = {};
      state.localUndo = [];
      state.localRedo = [];
      state.searchHits = {};
      state.activeFieldId = null;
      const res = await apiJson("/api/doc/new", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ filename: "Untitled.pdf" }),
      });
      state.currentPage = 0;
      applyDocState(res.doc, false);
      fitCanvasWidth();
      showToast("Created new blank A4 document");
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function importJsonFile(file) {
    try {
      const text = await file.text();
      const parsed = JSON.parse(text);
      await commitPendingOverlays(true);
      const res = await apiJson("/api/doc/fields/json", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(parsed),
      });
      applyDocState(res.doc, true);
      showToast(`Imported JSON and updated ${res.updated_count} field${res.updated_count === 1 ? "" : "s"}`);
    } catch (err) {
      showToast("JSON import failed: " + err.message, true);
    }
  }

  async function exportJsonData() {
    if (!state.doc.has_doc) return;
    try {
      const base = (state.doc.filename || "document").replace(/\.pdf$/i, "");
      const outName = `${base}_fields.json`;

      if (window.pywebview?.api?.save_json) {
        const res = await window.pywebview.api.save_json({ filename: outName });
        if (res?.cancelled) return;
        if (!res?.ok) throw new Error(res?.error || "Failed to save JSON");
        showToast(`Saved JSON: ${res.path}`);
        return;
      }

      const res = await apiJson("/api/doc/fields/json");
      const blob = new Blob([JSON.stringify(res.data, null, 2)], { type: "application/json;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = outName;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      showToast("Exported field JSON data");
    } catch (err) {
      showToast(err.message, true);
    }
  }

  async function importFiles(fileList, mode = "open") {
    const allFiles = Array.from(fileList || []);
    if (!allFiles.length) return;

    // Handle single dropped JSON file directly if doc is open
    if (allFiles.length === 1 && allFiles[0].name.toLowerCase().endsWith(".json")) {
      if (!state.doc.has_doc) {
        showToast("Please import a PDF or template document before importing JSON data", true);
        return;
      }
      await importJsonFile(allFiles[0]);
      return;
    }

    const docFiles = allFiles.filter((f) => !f.name.toLowerCase().endsWith(".json"));
    const pageSize = el.importPageSize.value || "fit";

    try {
      if (mode === "open") {
        state.overlays = {};
        state.localUndo = [];
        state.localRedo = [];
        state.searchHits = {};
        state.activeFieldId = null;
      } else {
        await commitPendingOverlays(true);
      }

      let lastDoc = null;
      for (let i = 0; i < docFiles.length; i++) {
        const f = docFiles[i];
        const actualMode = mode === "open" && i === 0 ? "open" : "insert";
        setStatus(`Importing (${i + 1}/${docFiles.length}): ${f.name}…`);
        const url = `/api/doc/import?filename=${encodeURIComponent(f.name)}&mode=${actualMode}&page_size=${pageSize}`;
        const res = await apiJson(url, { method: "POST", body: f });
        lastDoc = res.doc;
      }

      if (lastDoc) {
        if (mode === "open") {
          state.currentPage = 0;
          el.exportFilenameInput.value = "";
          el.pageImage.removeAttribute("src");
        }
        applyDocState(lastDoc, mode !== "open");
        if (mode === "open") fitCanvasWidth();
        const isImg = /\.(png|jpe?g|webp|bmp|gif|tiff?)$/i.test(docFiles[0].name);
        if (docFiles.length === 1 && isImg) {
          const ocrCount = state.fields.length;
          showToast(
            ocrCount > 0
              ? `Imported image ${docFiles[0].name} (detected ${ocrCount} editable field${ocrCount === 1 ? "" : "s"})`
              : `Imported image ${docFiles[0].name} (no text detected; use Add Text on the right drawer)`
          );
        } else {
          showToast(
            docFiles.length > 1
              ? `Merged and imported ${docFiles.length} files (${lastDoc.page_count} pages)`
              : `Imported ${docFiles[0].name}`
          );
        }
      }
    } catch (err) {
      showToast(err.message, true);
      setStatus("Import failed: " + err.message);
    }
  }

  function fitCanvasWidth() {
    const pg = currentPageObj();
    if (!pg) return;
    const stageW = el.canvasStage.clientWidth || window.innerWidth;
    const pad = stageW < 640 ? 24 : 72;
    const avail = Math.max(220, stageW - pad);
    state.zoom = Math.max(0.3, Math.min(2.0, avail / pg.width));
    renderCurrentPage(state.fields);
  }

  async function handleUndo() {
    if (state.localUndo.length > 0) {
      state.localRedo.push(JSON.stringify(state.overlays));
      state.overlays = JSON.parse(state.localUndo.pop());
      state.selectedId = null;
      renderOverlays();
      renderInspector();
      updateToolbarButtons();
      return;
    }
    if (state.doc.can_undo) {
      try {
        const res = await apiJson("/api/doc/undo", { method: "POST", body: "{}" });
        applyDocState(res.doc, true);
        showToast("Undid last action");
      } catch (err) {
        showToast(err.message, true);
      }
    }
  }

  async function handleRedo() {
    if (state.localRedo.length > 0) {
      state.localUndo.push(JSON.stringify(state.overlays));
      state.overlays = JSON.parse(state.localRedo.pop());
      state.selectedId = null;
      renderOverlays();
      renderInspector();
      updateToolbarButtons();
      return;
    }
    if (state.doc.can_redo) {
      try {
        const res = await apiJson("/api/doc/redo", { method: "POST", body: "{}" });
        applyDocState(res.doc, true);
        showToast("Redid action");
      } catch (err) {
        showToast(err.message, true);
      }
    }
  }

  async function exportImage(fmt = "png") {
    if (!state.doc.has_doc) return;
    const norm = fmt === "jpg" ? "jpg" : "png";
    try {
      setStatus(`Generating and exporting ${norm.toUpperCase()} image…`);
      const rawName = el.exportFilenameInput.value.trim() || state.doc.filename || "exported";
      const stem = rawName.replace(/\.(pdf|png|jpe?g|webp|bmp)$/i, "") || "exported";
      const filename = `${stem}.${norm}`;

      if (window.pywebview?.api?.save_image) {
        const res = await window.pywebview.api.save_image({
          page_index: state.currentPage,
          format: norm,
          overlays: state.overlays,
          filename,
        });
        if (res?.cancelled) {
          setStatus("Export cancelled");
          return;
        }
        if (!res?.ok) throw new Error(res?.error || `Failed to export ${norm.toUpperCase()}`);
        showToast(`Saved ${norm.toUpperCase()} image`);
        setStatus(`Exported to: ${res.path}`);
        return;
      }

      const res = await fetch("/api/doc/export-image", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          page_index: state.currentPage,
          format: norm,
          overlays: state.overlays,
          filename,
        }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error || "Image export failed");
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      showToast(`${norm.toUpperCase()} image exported`);
      setStatus(`Exported current page as ${norm.toUpperCase()}`);
    } catch (err) {
      showToast(err.message, true);
      setStatus("Export failed: " + err.message);
    }
  }

  async function exportPdf(pageRange = "") {
    if (!state.doc.has_doc) return;
    try {
      setStatus("Generating and exporting PDF…");
      const rawName = el.exportFilenameInput.value.trim() || state.doc.filename || "exported.pdf";
      const filename = rawName.toLowerCase().endsWith(".pdf") ? rawName : `${rawName}.pdf`;

      if (window.pywebview?.api?.save_pdf) {
        const res = await window.pywebview.api.save_pdf({
          page_range: pageRange || null,
          overlays: state.overlays,
          filename,
        });
        if (res?.cancelled) {
          setStatus("Export cancelled");
          return;
        }
        if (!res?.ok) throw new Error(res?.error || "PDF export failed");
        showToast("PDF saved");
        setStatus(`Exported to: ${res.path}`);
        return;
      }

      const res = await fetch("/api/doc/export", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          page_range: pageRange || null,
          overlays: state.overlays,
          filename,
        }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.error || "Export failed");
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      showToast("PDF exported");
      setStatus("Exported PDF document");
    } catch (err) {
      showToast(err.message, true);
      setStatus("Export failed: " + err.message);
    }
  }

  async function runSearch() {
    const q = el.searchInput.value.trim();
    if (!q || !state.doc.has_doc) {
      state.searchHits = {};
      el.searchSummary.textContent = "";
      el.searchResultsList.innerHTML = "";
      renderSearchHighlights();
      return;
    }
    try {
      const res = await apiJson("/api/doc/search", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: q }),
      });
      state.searchHits = {};
      el.searchResultsList.innerHTML = "";
      el.searchSummary.textContent = `Found ${res.total_matches} match${res.total_matches === 1 ? "" : "es"} across ${res.results.length} page${res.results.length === 1 ? "" : "s"}`;
      res.results.forEach((r) => {
        state.searchHits[r.page_index] = r.rects;
        const item = document.createElement("div");
        item.className = "search-hit-item";
        item.innerHTML = `<span>Page ${r.page_index + 1}</span><strong>${r.count} match${r.count === 1 ? "" : "es"}</strong>`;
        item.onclick = () => goToPage(r.page_index);
        el.searchResultsList.appendChild(item);
      });
      if (res.results.length > 0 && !state.searchHits[state.currentPage]) {
        goToPage(res.results[0].page_index);
      } else {
        renderSearchHighlights();
      }
    } catch (err) {
      showToast(err.message, true);
    }
  }

  // Signature Pad
  let sigDrawing = false;
  let sigHasInk = false;
  const sigCtx = el.sigCanvas.getContext("2d");

  function clearSigPad() {
    sigCtx.clearRect(0, 0, el.sigCanvas.width, el.sigCanvas.height);
    sigHasInk = false;
  }

  function openSignatureModal() {
    clearSigPad();
    el.signatureModal.hidden = false;
  }

  el.sigCanvas.addEventListener("pointerdown", (e) => {
    sigDrawing = true;
    sigHasInk = true;
    const rect = el.sigCanvas.getBoundingClientRect();
    const x = (e.clientX - rect.left) * (el.sigCanvas.width / rect.width);
    const y = (e.clientY - rect.top) * (el.sigCanvas.height / rect.height);
    sigCtx.beginPath();
    sigCtx.moveTo(x, y);
  });

  el.sigCanvas.addEventListener("pointermove", (e) => {
    if (!sigDrawing) return;
    const rect = el.sigCanvas.getBoundingClientRect();
    const x = (e.clientX - rect.left) * (el.sigCanvas.width / rect.width);
    const y = (e.clientY - rect.top) * (el.sigCanvas.height / rect.height);
    sigCtx.strokeStyle = el.sigColor.value;
    sigCtx.lineWidth = parseFloat(el.sigWidth.value) || 3;
    sigCtx.lineCap = "round";
    sigCtx.lineJoin = "round";
    sigCtx.lineTo(x, y);
    sigCtx.stroke();
  });

  window.addEventListener("pointerup", () => {
    sigDrawing = false;
  });

  el.btnClearSigPad.onclick = clearSigPad;
  el.btnCloseSigModal.onclick = () => (el.signatureModal.hidden = true);
  el.btnCancelSigModal.onclick = () => (el.signatureModal.hidden = true);
  el.btnSavePlaceSig.onclick = () => {
    if (!sigHasInk) {
      showToast("Please draw a signature first", true);
      return;
    }
    const dataUrl = el.sigCanvas.toDataURL("image/png");
    const sigObj = { dataUrl, w: 180, h: 70 };
    state.savedSignatures.unshift(sigObj);
    if (state.savedSignatures.length > 8) state.savedSignatures.pop();
    persistSavedSignatures();
    el.signatureModal.hidden = true;
    placeImageOverlay(dataUrl, sigObj.w, sigObj.h, "signature");
  };

  // Watermark Modal
  el.btnWatermark.onclick = () => (el.watermarkModal.hidden = false);
  el.btnCloseWmModal.onclick = () => (el.watermarkModal.hidden = true);
  el.btnCancelWmModal.onclick = () => (el.watermarkModal.hidden = true);
  el.wmOpacity.oninput = () => {
    el.wmOpacityVal.textContent = `${Math.round(parseFloat(el.wmOpacity.value) * 100)}%`;
  };
  el.btnApplyWatermark.onclick = async () => {
    try {
      await commitPendingOverlays(true);
      const res = await apiJson("/api/doc/watermark", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          text: el.wmText.value,
          font_size: parseFloat(el.wmFontSize.value) || 44,
          angle: parseFloat(el.wmAngle.value) || 35,
          color: el.wmColor.value,
          opacity: parseFloat(el.wmOpacity.value) || 0.22,
          page_range: el.wmRange.value.trim() || null,
        }),
      });
      el.watermarkModal.hidden = true;
      applyDocState(res.doc, true);
      showToast("Watermark applied");
    } catch (err) {
      showToast(err.message, true);
    }
  };

  // Event Bindings
  function closeDropdowns() {
    el.importDropdown.classList.remove("open");
    el.exportImageDropdown.classList.remove("open");
    el.btnImportTrigger.setAttribute("aria-expanded", "false");
    el.btnExportImgTrigger.setAttribute("aria-expanded", "false");
  }

  function positionDropdown(trigger, menu, dropdown) {
    const wasOpen = dropdown.classList.contains("open");
    closeDropdowns();
    if (wasOpen) return;
    dropdown.classList.add("open");
    trigger.setAttribute("aria-expanded", "true");
    const r = trigger.getBoundingClientRect();
    const menuW = Math.max(menu.offsetWidth || 268, 240);
    menu.style.top = `${Math.round(r.bottom + 6)}px`;
    menu.style.left = `${Math.round(Math.max(8, Math.min(window.innerWidth - menuW - 8, r.left)))}px`;
  }

  el.btnImportTrigger.onclick = (e) => {
    e.stopPropagation();
    positionDropdown(el.btnImportTrigger, el.importMenu, el.importDropdown);
  };
  el.btnExportImgTrigger.onclick = (e) => {
    e.stopPropagation();
    positionDropdown(el.btnExportImgTrigger, el.exportImgMenu, el.exportImageDropdown);
  };
  document.addEventListener("click", closeDropdowns);
  el.exportImgMenu.querySelectorAll("button[data-export-img]").forEach((btn) => {
    btn.onclick = () => {
      closeDropdowns();
      exportImage(btn.dataset.exportImg || "png");
    };
  });
  el.importMenu.querySelectorAll("button[data-import-mode]").forEach((btn) => {
    btn.onclick = () => {
      closeDropdowns();
      const m = btn.dataset.importMode;
      if (m === "open") el.fileInputOpen.click();
      else if (m === "insert") el.fileInputInsert.click();
      else if (m === "new-blank") createNewBlankDoc();
      else if (m === "image-overlay") {
        if (!state.doc.has_doc) {
          showToast("Please import or create a document first", true);
          return;
        }
        el.fileInputImageOverlay.click();
      }
    };
  });

  el.btnPrevPage.onclick = () => goToPage(state.currentPage - 1);
  el.btnNextPage.onclick = () => goToPage(state.currentPage + 1);
  el.btnImportJson.onclick = () => {
    closeDropdowns();
    el.fileInputJson.click();
  };
  el.btnExportJson.onclick = () => {
    closeDropdowns();
    exportJsonData();
  };
  el.chkShowBoxes.onchange = () => {
    state.showBoxes = el.chkShowBoxes.checked;
    el.pageWrapper.classList.toggle("show-boxes", state.showBoxes);
  };
  if (el.btnToggleFields) {
    el.btnToggleFields.onclick = () => {
      if (!state.doc.has_doc) return;
      state.fieldsOpen = !state.fieldsOpen;
      if (state.fieldsOpen && window.innerWidth < 1024) {
        state.drawerOpen = false;
      }
      syncPanelsLayout();
    };
  }
  if (el.btnCloseFields) {
    el.btnCloseFields.onclick = () => {
      state.fieldsOpen = false;
      syncPanelsLayout();
    };
  }
  if (el.btnCloseDrawer) {
    el.btnCloseDrawer.onclick = () => {
      state.drawerOpen = false;
      syncPanelsLayout();
    };
  }
  if (el.drawerBackdrop) {
    el.drawerBackdrop.onclick = () => {
      state.fieldsOpen = false;
      state.drawerOpen = false;
      syncPanelsLayout();
    };
  }
  el.btnToggleDrawer.onclick = () => {
    state.drawerOpen = !state.drawerOpen;
    if (state.drawerOpen && window.innerWidth < 1024) {
      state.fieldsOpen = false;
    }
    syncPanelsLayout();
    if (state.drawerOpen && state.doc.has_doc) {
      renderThumbnails();
    }
  };
  let resizeTimer = null;
  window.addEventListener("resize", () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(() => {
      closeDropdowns();
      syncPanelsLayout();
    }, 100);
  });
  el.btnResetPage.onclick = async () => {
    if (!state.doc.has_doc) return;
    try {
      const res = await apiJson(`/api/doc/page/${state.currentPage}/fields/reset`, {
        method: "POST",
        body: "{}",
      });
      applyDocState(res.doc, true, res.fields);
      showToast("Restored original text and layout for this page");
    } catch (err) {
      showToast(err.message, true);
    }
  };

  el.fieldFilterInput.addEventListener("input", () => {
    state.fieldFilter = el.fieldFilterInput.value;
    renderFieldsSidebar();
  });

  el.btnDropSelect.onclick = () => el.fileInputOpen.click();
  el.btnDropNewBlank.onclick = createNewBlankDoc;
  el.btnInsertPageDoc.onclick = () => el.fileInputInsert.click();
  el.btnInsertBlank.onclick = insertBlankPage;

  el.fileInputOpen.onchange = () => {
    importFiles(el.fileInputOpen.files, "open");
    el.fileInputOpen.value = "";
  };
  el.fileInputInsert.onchange = () => {
    importFiles(el.fileInputInsert.files, "insert");
    el.fileInputInsert.value = "";
  };
  el.fileInputJson.onchange = () => {
    const f = el.fileInputJson.files?.[0];
    el.fileInputJson.value = "";
    if (f) importJsonFile(f);
  };
  el.fileInputImageOverlay.onchange = () => {
    const f = el.fileInputImageOverlay.files?.[0];
    el.fileInputImageOverlay.value = "";
    if (!f) return;
    const reader = new FileReader();
    reader.onload = () => {
      const img = new Image();
      img.onload = () => placeImageOverlay(reader.result, img.naturalWidth, img.naturalHeight, "image");
      img.src = reader.result;
    };
    reader.readAsDataURL(f);
  };

  // Drag & Drop onto whole window
  window.addEventListener("dragover", (e) => {
    if (e.dataTransfer?.types?.includes("Files")) {
      e.preventDefault();
      el.canvasStage.classList.add("drag-active");
    }
  });
  el.canvasStage.addEventListener("dragleave", (e) => {
    if (e.target === el.canvasStage) {
      el.canvasStage.classList.remove("drag-active");
    }
  });
  window.addEventListener("drop", (e) => {
    if (e.dataTransfer?.files?.length) {
      e.preventDefault();
      el.canvasStage.classList.remove("drag-active");
      const files = e.dataTransfer.files;
      if (files.length === 1 && files[0].name.toLowerCase().endsWith(".json")) {
        importFiles(files, "json");
      } else {
        importFiles(files, state.doc.has_doc ? "open" : "open");
      }
    }
  });

  // Drawer tool & tab switches
  document.querySelectorAll(".tool-btn").forEach((btn) => {
    btn.onclick = () => setTool(btn.dataset.tool);
  });

  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const target = btn.dataset.tab;
      $("tabPages").classList.toggle("active", target === "pages");
      $("tabAnnotate").classList.toggle("active", target === "annotate");
      $("tabSearchSplit").classList.toggle("active", target === "search-split");
    };
  });

  // Selection Quick Bar
  el.selectionQuickBar.addEventListener("mousedown", (e) => {
    e.stopPropagation();
    e.preventDefault();
  });
  el.btnSqbEdit.onclick = () => {
    const sel = state.activeSelection;
    if (!sel || !sel.seg) {
      showToast("Editing across multiple fields at once is not supported; edit or copy one field at a time", true);
      return;
    }
    openWysiwygEditor(sel.seg, [sel.start, sel.end]);
  };
  el.btnSqbErase.onclick = async () => {
    const sel = state.activeSelection;
    if (!sel || !sel.seg) {
      showToast("Select text within a single field to erase", true);
      return;
    }
    const field = sel.seg;
    const remaining = field.text.slice(0, sel.start) + field.text.slice(sel.end);
    hideSelectionQuickBar();
    await commitFieldUpdate(field.id, { text: remaining }, false);
    showToast("Erased selected text");
  };
  el.btnSqbCopy.onclick = async () => {
    const txt = state.activeSelection?.text || window.getSelection()?.toString() || "";
    if (!txt) return;
    try {
      await navigator.clipboard.writeText(txt);
      showToast("Copied selected text");
    } catch {
      showToast("Copy failed, please use Cmd/Ctrl+C", true);
    }
    hideSelectionQuickBar();
  };

  // In-Place Excel-Style Inline Editor
  el.wysiwygEditor.addEventListener("mousedown", (e) => e.stopPropagation());
  el.excelFormatBar.addEventListener("mousedown", (e) => {
    e.stopPropagation();
    const tag = e.target?.tagName;
    if (tag !== "INPUT" && tag !== "SELECT") {
      e.preventDefault();
    }
  });
  el.wysiwygInput.addEventListener("input", autoResizeWysiwyg);
  el.wysiwygInput.addEventListener("keydown", async (e) => {
    if (e.key === "Escape") {
      e.preventDefault();
      closeWysiwygEditor();
    } else if (e.key === "Tab") {
      e.preventDefault();
      if (!state.editingField || !state.fields.length) return;
      const curIdx = state.fields.findIndex((item) => item.id === state.editingField.id);
      const step = e.shiftKey ? -1 : 1;
      const nextIdx = (curIdx + step + state.fields.length) % state.fields.length;
      const nextId = state.fields[nextIdx]?.id;
      if (el.wysiwygInput.value !== state.editingField.text) {
        await submitWysiwygEdit(el.wysiwygInput.value);
      } else {
        closeWysiwygEditor();
      }
      const nextField = state.fields.find((item) => item.id === nextId);
      if (nextField) {
        setActiveFieldHighlight(nextField.id, true, true);
        openWysiwygEditor(nextField, [0, (nextField.text || "").length]);
      }
    } else if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submitWysiwygEdit(el.wysiwygInput.value);
    } else if ((e.metaKey || e.ctrlKey) && e.key === "Enter") {
      e.preventDefault();
      submitWysiwygEdit(el.wysiwygInput.value);
    }
  });
  el.wbSizeDown.onclick = (e) => {
    const step = e.shiftKey ? 2.0 : 0.5;
    const nextSize = Number(Math.max(5, (parseFloat(el.wbFontSize.value) || 12) - step).toFixed(1));
    applyActiveFieldStyle({ font_size: nextSize }, !!state.editingField);
  };
  el.wbSizeUp.onclick = (e) => {
    const step = e.shiftKey ? 2.0 : 0.5;
    const nextSize = Number(Math.min(96, (parseFloat(el.wbFontSize.value) || 12) + step).toFixed(1));
    applyActiveFieldStyle({ font_size: nextSize }, !!state.editingField);
  };
  el.wbFontSize.addEventListener("change", () => {
    const nextSize = Number(Math.max(5, Math.min(96, parseFloat(el.wbFontSize.value) || 12)).toFixed(1));
    applyActiveFieldStyle({ font_size: nextSize }, !!state.editingField);
  });
  el.wbFontFamily.addEventListener("change", () => {
    applyActiveFieldStyle({ font_family: el.wbFontFamily.value || "auto" }, !!state.editingField);
  });
  el.wbBold.onclick = () => {
    const nextBold = !el.wbBold.classList.contains("active");
    applyActiveFieldStyle({ bold: nextBold }, !!state.editingField);
  };
  el.wbItalic.onclick = () => {
    const nextItalic = !el.wbItalic.classList.contains("active");
    applyActiveFieldStyle({ italic: nextItalic }, !!state.editingField);
  };
  el.wbTextColor.addEventListener("change", () => {
    applyActiveFieldStyle({ color: el.wbTextColor.value || "#161922" }, !!state.editingField);
  });
  el.wbBgColor.addEventListener("change", () => {
    applyActiveFieldStyle({ bg_color: el.wbBgColor.value || "#ffffff" }, !!state.editingField);
  });
  el.wbAlign.addEventListener("change", () => {
    applyActiveFieldStyle({ align: el.wbAlign.value || "left" }, !!state.editingField);
  });
  el.wbMatchNeighbor.onclick = () => {
    const targetId = state.editingField?.id || state.activeFieldId;
    const cur = state.fields.find((f) => f.id === targetId);
    const nb = findNearestNeighborField(cur);
    if (!nb) {
      showToast("No neighboring fields available on this page", true);
      return;
    }
    applyActiveFieldStyle(
      {
        font_size: nb.font_size,
        bold: !!nb.is_bold,
        italic: !!nb.is_italic,
        font_family: nb.font_family || "auto",
        color: nb.color || "#161922",
      },
      !!state.editingField
    );
    showToast(`Matched row "${nb.label}" (${nb.font_size}pt${nb.is_bold ? " bold" : ""})`);
  };
  el.wbApply.onclick = () => {
    if (state.editingField) submitWysiwygEdit(el.wysiwygInput.value);
    else showToast("Style applied");
  };
  el.wbResetPos.onclick = async () => {
    const targetId = state.editingField?.id || state.activeFieldId;
    if (!targetId) return;
    if (state.editingField) closeWysiwygEditor();
    await commitFieldUpdate(targetId, { offset_x: 0, offset_y: 0 }, false);
    showToast("Restored original field position");
  };
  el.wbErase.onclick = async () => {
    if (state.editingField) {
      submitWysiwygEdit("");
      return;
    }
    if (!state.activeFieldId) return;
    await commitFieldUpdate(state.activeFieldId, { text: "" }, false);
    showToast("Field erased");
  };
  el.wbCancel.onclick = closeWysiwygEditor;

  document.addEventListener("mousedown", (e) => {
    if (suppressNextLayerClick) {
      suppressNextLayerClick = false;
      return;
    }
    if (!el.selectionQuickBar.hidden && !el.selectionQuickBar.contains(e.target)) {
      hideSelectionQuickBar();
    }
    if (
      !el.wysiwygEditor.hidden &&
      !el.wysiwygEditor.contains(e.target) &&
      !el.excelFormatBar.contains(e.target)
    ) {
      if (state.editingField && el.wysiwygInput.value !== state.editingField.text) {
        submitWysiwygEdit(el.wysiwygInput.value);
      } else {
        closeWysiwygEditor();
      }
    }
  });

  // Topbar Controls
  el.btnUndo.onclick = handleUndo;
  el.btnRedo.onclick = handleRedo;
  el.btnZoomOut.onclick = () => {
    state.zoom = Math.max(0.4, state.zoom - 0.15);
    renderCurrentPage(state.fields);
  };
  el.btnZoomIn.onclick = () => {
    state.zoom = Math.min(3.0, state.zoom + 0.15);
    renderCurrentPage(state.fields);
  };
  el.btnZoomFit.onclick = fitCanvasWidth;
  el.btnCommitOverlays.onclick = () => commitPendingOverlays(false).catch((e) => showToast(e.message, true));
  el.btnExportPdf.onclick = () => exportPdf("");
  el.btnSplitExport.onclick = () => exportPdf(el.splitRangeInput.value.trim());

  el.btnSearchRun.onclick = runSearch;
  el.searchInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") runSearch();
  });

  // Keyboard Shortcuts
  document.addEventListener("keydown", (e) => {
    const tag = document.activeElement?.tagName;
    const isTyping = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT";

    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "z") {
      if (isTyping && tag === "TEXTAREA") return;
      e.preventDefault();
      if (e.shiftKey) handleRedo();
      else handleUndo();
      return;
    }

    if (isTyping) return;

    if (state.tool === "edit-text" && !state.editingField && state.activeSelection?.seg) {
      const sel = state.activeSelection;
      if (e.key === "Enter") {
        e.preventDefault();
        openWysiwygEditor(sel.seg, [sel.start, sel.end]);
        return;
      }
      if (e.key === "Backspace" || e.key === "Delete") {
        e.preventDefault();
        const field = sel.seg;
        const pos = sel.start;
        openWysiwygEditor(field, [pos, pos]);
        el.wysiwygInput.value = field.text.slice(0, sel.start) + field.text.slice(sel.end);
        el.wysiwygInput.setSelectionRange(pos, pos);
        autoResizeWysiwyg();
        return;
      }
      if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {
        e.preventDefault();
        const field = sel.seg;
        const pos = sel.start + e.key.length;
        openWysiwygEditor(field, [pos, pos]);
        el.wysiwygInput.value = field.text.slice(0, sel.start) + e.key + field.text.slice(sel.end);
        el.wysiwygInput.setSelectionRange(pos, pos);
        autoResizeWysiwyg();
        return;
      }
    }

    if (e.key === "Delete" || e.key === "Backspace") {
      if (state.selectedId) {
        e.preventDefault();
        deleteSelectedItem();
      }
    } else if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(e.key)) {
      if (state.tool === "edit-text" && state.activeFieldId && !state.editingField) {
        const activeF = state.fields.find((f) => f.id === state.activeFieldId);
        if (activeF) {
          e.preventDefault();
          const step = e.shiftKey ? 3.0 : 0.5;
          const dx = e.key === "ArrowLeft" ? -step : e.key === "ArrowRight" ? step : 0;
          const dy = e.key === "ArrowUp" ? -step : e.key === "ArrowDown" ? step : 0;
          commitFieldUpdate(
            activeF.id,
            {
              offset_x: Number(((activeF.offset_x || 0) + dx).toFixed(2)),
              offset_y: Number(((activeF.offset_y || 0) + dy).toFixed(2)),
            },
            false
          );
        }
      }
    } else if (e.key === "Escape") {
      if (state.activeSelection) {
        hideSelectionQuickBar();
        window.getSelection()?.removeAllRanges();
        return;
      }
      state.selectedId = null;
      state.editingTextOverlayId = null;
      renderOverlays();
    }
  });

  async function init() {
    loadSavedSignatures();
    syncPanelsLayout();
    renderInspector();
    renderFieldsSidebar();
    try {
      const res = await apiJson("/api/doc/info");
      applyDocState(res.doc, false);
      if (res.doc?.has_doc && window.innerWidth < 1024) {
        fitCanvasWidth();
      }
    } catch {
      updateToolbarButtons();
    }
  }

  init();
})();
