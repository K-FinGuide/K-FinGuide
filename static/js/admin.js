(() => {
  "use strict";

  const $ = (selector) => document.querySelector(selector);
  const state = { reports: [], logs: [], toastTimer: null };
  const notice = $("#admin-notice");

  function safeDate(value) {
    if (!value) return "—";
    const parsed = new Date(value.includes("T") ? value : value.replace(" ", "T") + "Z");
    return Number.isNaN(parsed.getTime()) ? String(value) : parsed.toLocaleString("ko-KR");
  }

  function addText(parent, tag, className, value) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    node.textContent = value == null || value === "" ? "—" : String(value);
    parent.append(node);
    return node;
  }

  async function api(path, options = {}) {
    const response = await fetch(path, {
      credentials: "same-origin",
      cache: "no-store",
      ...options,
      headers: {
        Accept: "application/json",
        ...(options.body ? {
          "Content-Type": "application/json",
          "X-CSRF-Token": document.querySelector('meta[name="csrf-token"]')?.content || "",
        } : {}),
        ...(options.headers || {}),
      },
    });
    let data = {};
    try { data = await response.json(); } catch (_) { /* API may return an empty body. */ }
    if (!response.ok) {
      const error = new Error(data.error?.message || `요청에 실패했습니다 (${response.status}).`);
      error.status = response.status;
      throw error;
    }
    return data;
  }

  function setNotice(message, type = "info") {
    notice.textContent = message;
    notice.className = `admin-notice ${type}`;
  }

  function showToast(message) {
    const toast = $("#admin-toast");
    toast.textContent = message;
    toast.classList.add("visible");
    clearTimeout(state.toastTimer);
    state.toastTimer = setTimeout(() => toast.classList.remove("visible"), 2800);
  }

  function normalizeStatus(status) {
    return ({ ok: "answered", no_source: "no_evidence" })[status] || status;
  }

  function statusLabel(status) {
    const normalized = normalizeStatus(status);
    return ({ answered: "근거 확인", no_evidence: "자료 부족", out_of_scope: "범위 밖", needs_clarification: "질문 확인 필요", error: "오류", open: "미처리", reviewing: "확인 중", resolved: "완료" })[normalized] || normalized || "—";
  }

  function sourceLink(source) {
    const value = source?.url || source?.source_url;
    if (!value) return null;
    try {
      const url = new URL(value, window.location.origin);
      return url.protocol === "https:" ? url.href : null;
    } catch (_) { return null; }
  }

  function appendSources(container, sources) {
    const heading = addText(container, "h4", "admin-subheading", `인용 자료 (${sources.length})`);
    heading.setAttribute("aria-label", "답변에 인용된 문서 검색 결과");
    if (!sources.length) {
      addText(container, "p", "admin-muted", "답변에 연결된 출처가 없습니다.");
      return;
    }
    const list = document.createElement("ul");
    list.className = "admin-source-list";
    sources.forEach((source) => {
      const item = document.createElement("li");
      const link = document.createElement("a");
      const href = sourceLink(source);
      link.textContent = source.title || source.document_id || source.source_id || source.id || "제목 없는 자료";
      if (href) { link.href = href; link.target = "_blank"; link.rel = "noopener noreferrer"; }
      else link.setAttribute("aria-disabled", "true");
      item.append(link);
      const meta = [source.bank, source.published, source.collected_at || source.collected_date, source.category].filter(Boolean).join(" · ");
      if (meta) addText(item, "small", "admin-muted", meta);
      list.append(item);
    });
    container.append(list);
  }

  function appendClassification(container, response) {
    const predictions = Array.isArray(response?.classification) ? response.classification : [];
    addText(container, "h4", "admin-subheading", "질문 분류 결과");
    if (!predictions.length) {
      addText(container, "p", "admin-muted", "분류 정보가 응답에 포함되지 않았습니다. (버전 A 또는 분류기 미연결일 수 있습니다.)");
      return;
    }
    const list = document.createElement("ul");
    list.className = "admin-classification-list";
    predictions.forEach((item) => {
      const row = document.createElement("li");
      const score = Number(item.confidence);
      const title = `${item.label || "기타"}${Number.isFinite(score) ? ` · 신뢰도 ${Math.round(score * 100)}%` : ""}`;
      addText(row, "strong", "", title);
      if (Array.isArray(item.keywords) && item.keywords.length) addText(row, "span", "admin-keywords", `판단 단어: ${item.keywords.join(", ")}`);
      list.append(row);
    });
    container.append(list);
  }

  function renderReports() {
    const root = $("#report-list");
    root.replaceChildren();
    $("#report-count").textContent = `${state.reports.length}건`;
    $("#metric-open").textContent = String(state.reports.filter((item) => item.status !== "resolved").length);
    if (!state.reports.length) {
      addText(root, "p", "admin-empty", "접수된 신고가 없습니다.");
      return;
    }
    state.reports.forEach((report) => {
      const card = document.createElement("article");
      card.className = "admin-report-card";
      const top = document.createElement("div");
      top.className = "admin-report-top";
      const title = document.createElement("div");
      addText(title, "strong", "", `신고 · ${safeDate(report.created_at)}`);
      addText(title, "span", `admin-status ${normalizeStatus(report.status || "open")}`, statusLabel(report.status || "open"));
      top.append(title);
      const select = document.createElement("select");
      select.setAttribute("aria-label", "신고 처리 상태 변경");
      [["open", "미처리"], ["reviewing", "확인 중"], ["resolved", "완료"]].forEach(([value, label]) => {
        const option = document.createElement("option"); option.value = value; option.textContent = label; option.selected = (report.status || "open") === value; select.append(option);
      });
      select.addEventListener("change", () => updateReport(report.id, select.value, select));
      top.append(select);
      card.append(top);
      addText(card, "p", "admin-report-detail", report.detail);

      const details = document.createElement("details");
      details.className = "admin-turn-details";
      const summary = document.createElement("summary"); summary.textContent = "관련 질문·답변과 근거 보기"; details.append(summary);
      const turn = document.createElement("div"); turn.className = "admin-turn-body";
      addText(turn, "h4", "admin-subheading", "저장된 질문 (마스킹 적용)");
      addText(turn, "p", "admin-quoted-text", report.question);
      addText(turn, "h4", "admin-subheading", `답변 · ${statusLabel(report.response?.status)}`);
      addText(turn, "p", "admin-quoted-text", report.response?.answer);
      appendClassification(turn, report.response);
      appendSources(turn, Array.isArray(report.response?.sources) ? report.response.sources : []);
      details.append(turn); card.append(details); root.append(card);
    });
  }

  async function updateReport(id, status, control) {
    control.disabled = true;
    try {
      await api(`/api/admin/reports/${encodeURIComponent(id)}`, { method: "PATCH", body: JSON.stringify({ status }) });
      const report = state.reports.find((item) => item.id === id);
      if (report) report.status = status;
      renderReports();
      showToast("신고 상태를 저장했습니다.");
    } catch (error) {
      control.disabled = false;
      showToast(error.message);
    }
  }

  function renderLogs() {
    const body = $("#log-rows");
    body.replaceChildren();
    $("#log-count").textContent = `${state.logs.length}건`;
    $("#metric-total").textContent = String(state.logs.length);
    $("#metric-answered").textContent = String(state.logs.filter((item) => ["answered", "ok"].includes(item.status)).length);
    const times = state.logs.map((item) => Number(item.latency_ms)).filter((item) => Number.isFinite(item) && item >= 0);
    $("#metric-latency").textContent = times.length ? `${Math.round(times.reduce((sum, item) => sum + item, 0) / times.length)} ms` : "—";
    if (!state.logs.length) {
      const row = document.createElement("tr"); const cell = document.createElement("td"); cell.colSpan = 5; cell.className = "admin-empty"; cell.textContent = "표시할 처리 로그가 없습니다."; row.append(cell); body.append(row); return;
    }
    state.logs.forEach((log) => {
      const row = document.createElement("tr");
      [safeDate(log.created_at), log.version ? `버전 ${log.version}` : "—", statusLabel(log.status), log.stage || "—", Number.isFinite(Number(log.latency_ms)) ? `${log.latency_ms} ms` : "—"].forEach((value) => addText(row, "td", "", value));
      body.append(row);
    });
  }

  async function refresh() {
    const button = $("#refresh-admin");
    button.disabled = true;
    setNotice("관리자 로그와 신고를 불러오고 있습니다.");
    try {
      const [reports, logs] = await Promise.all([api("/api/admin/reports"), api("/api/admin/logs")]);
      state.reports = Array.isArray(reports.reports) ? reports.reports : [];
      state.logs = Array.isArray(logs.logs) ? logs.logs : [];
      renderReports(); renderLogs();
      $("#updated-at").textContent = `마지막 확인 ${new Date().toLocaleTimeString("ko-KR")}`;
      setNotice("관리자 데이터가 연결되었습니다. 질문·신고는 백엔드가 저장한 마스킹 결과를 표시합니다.", "success");
    } catch (error) {
      if (error.status === 401) {
        setNotice("관리자 인증이 필요합니다. 이 화면은 비밀 키를 저장하지 않습니다. 배포 서버에서 관리자 로그인 세션 또는 서버 측 프록시가 /api/admin 요청에 인증을 연결해야 합니다.", "warning");
      } else {
        setNotice(`${error.message} Flask 서버가 실행 중인지, 같은 주소에서 /api/admin 경로에 접근할 수 있는지 확인해 주세요.`, "warning");
      }
    } finally {
      button.disabled = false;
    }
  }

  $("#refresh-admin").addEventListener("click", refresh);
  refresh();
})();
