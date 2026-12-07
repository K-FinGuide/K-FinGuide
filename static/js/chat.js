(() => {
  "use strict";

  const LANGUAGES = [
    { code: "ko", flag: "🇰🇷", native: "한국어" },
    { code: "en", flag: "🇺🇸", native: "English" },
    { code: "zh-Hans", flag: "🇨🇳", native: "简体中文" },
    { code: "vi", flag: "🇻🇳", native: "Tiếng Việt" },
    { code: "ru", flag: "🇷🇺", native: "Русский" },
  ];

  const TEXT = {
    ko: {
      auto: "자동 감지", newChat: "새 질문", guideLabel: "빠른 금융 가이드", arrivalGuide: "한국에 처음 왔어요",
      accountUse: "계좌는 언제 필요할까요?", remittance: "해외송금 알아보기", privacyTitle: "개인정보 보호",
      privacyText: "민감한 정보는 가린 뒤 처리합니다. 비밀번호나 전체 계좌번호는 입력하지 마세요.",
      summaryCard: "상담 요약 카드", languageLabel: "화면 언어", eyebrow: "한국 은행 이용 안내",
      welcomeTitle: "한국에서의 금융 생활,<br>편하게 물어보세요.",
      welcomeDescription: "계좌 개설, 예·적금, 해외송금 정보를 쉬운 말로 안내해 드려요.",
      suggestAccount: "계좌 개설 서류가 궁금해요", suggestRemit: "해외송금 방법을 알고 싶어요",
      suggestSavings: "예금과 적금의 차이는 뭔가요?", questionLabel: "질문 입력",
      placeholder: "궁금한 금융 정보를 물어보세요…", inputHint: "개인정보를 제외하고 질문해 주세요",
      send: "보내기", disclaimer: "AI 안내는 참고용입니다. 실제 거래 조건과 가입 가능 여부는 해당 금융기관에 확인하세요.",
      assistant: "K-FinGuide", you: "나", sources: "참고한 공식 자료", noSources: "표시할 출처가 없습니다.",
      report: "답변 신고", reportEyebrow: "답변 개선에 도움을 주세요", reportTitle: "이 답변에 문제가 있나요?",
      reportLabel: "신고 내용", reportPlaceholder: "어떤 점이 잘못되었는지 적어주세요.", cancel: "취소",
      submitReport: "신고 보내기", summaryTitle: "은행 방문 전에 확인해요", summaryEmpty: "요약할 수 있는 답변이 아직 없어요. 먼저 질문해 주세요.",
      statuses: { answered: "근거 확인", no_evidence: "자료 부족", out_of_scope: "지원 범위 밖", needs_clarification: "질문 확인 필요" },
      category: { account: "계좌 개설", savings: "예·적금", remittance: "해외송금", other: "기타" },
      detected: "감지된 언어", confidence: "확신도", guideEmpty: "이 언어로 등록된 안내 자료가 없습니다.",
      loading: "공식 자료를 확인하고 있어요", invalidQuestion: "질문을 1~1,000자로 입력해 주세요.",
      requestFailed: "요청을 처리하지 못했어요. 잠시 후 다시 시도해 주세요.",
      reportSent: "답변 신고를 보냈어요.", reportFailed: "신고를 보내지 못했어요.", historyFailed: "이전 대화를 불러오지 못했어요.",
      sourceMeta: "수집일", published: "게시일", bank: "은행", guide: "안내", purpose: "상담 목적", documents: "준비할 서류",
      questions: "나눈 질문", copy: "복사", copied: "답변을 복사했어요.",
    },
    en: {
      auto: "Auto detect", newChat: "New question", guideLabel: "Quick guides", arrivalGuide: "I just arrived in Korea",
      accountUse: "When do I need a bank account?", remittance: "Explore remittance", privacyTitle: "Your privacy",
      privacyText: "Sensitive details are masked before processing. Never enter a password or full account number.",
      summaryCard: "Consultation card", languageLabel: "Display language", eyebrow: "Banking in Korea",
      welcomeTitle: "Your financial life in Korea,<br>made easier to understand.",
      welcomeDescription: "Ask about opening an account, savings, or sending money overseas.",
      suggestAccount: "What documents do I need to open an account?", suggestRemit: "How can I send money abroad?",
      suggestSavings: "What is the difference between savings products?", questionLabel: "Type your question",
      placeholder: "Ask about banking in Korea…", inputHint: "Leave out personal information",
      send: "Send", disclaimer: "AI guidance is for reference. Confirm transaction terms and eligibility with the financial institution.",
      assistant: "K-FinGuide", you: "You", sources: "Official sources used", noSources: "No sources to show.",
      report: "Report answer", reportEyebrow: "Help us improve", reportTitle: "Is something wrong with this answer?",
      reportLabel: "Report details", reportPlaceholder: "Tell us what seems incorrect.", cancel: "Cancel",
      submitReport: "Send report", summaryTitle: "Before visiting a bank", summaryEmpty: "There are no answered questions to summarize yet.",
      statuses: { answered: "Sources checked", no_evidence: "Not enough sources", out_of_scope: "Outside the service scope", needs_clarification: "Please clarify" },
      category: { account: "Account opening", savings: "Savings", remittance: "Remittance", other: "Other" },
      detected: "Detected language", confidence: "Confidence", guideEmpty: "No guide is available in this language.",
      loading: "Checking official sources", invalidQuestion: "Enter a question between 1 and 1,000 characters.",
      requestFailed: "We could not process that request. Please try again.", reportSent: "Your report was sent.", reportFailed: "We could not send the report.",
      historyFailed: "We could not load your recent conversation.", sourceMeta: "Collected", published: "Published", bank: "Bank", guide: "Guide",
      purpose: "Purpose", documents: "Documents to prepare", questions: "Questions asked", copy: "Copy", copied: "Answer copied.",
    },
    "zh-Hans": {
      auto: "自动识别", newChat: "新问题", guideLabel: "快速指南", arrivalGuide: "我刚来到韩国",
      accountUse: "什么时候需要银行账户？", remittance: "了解海外汇款", privacyTitle: "个人信息保护",
      privacyText: "处理前会隐藏敏感信息。请勿输入密码或完整账号。", summaryCard: "咨询摘要卡", languageLabel: "显示语言",
      eyebrow: "韩国银行使用指南", welcomeTitle: "在韩国的金融生活，<br>轻松提问。", welcomeDescription: "可以询问开户、储蓄和海外汇款。",
      suggestAccount: "开户需要哪些文件？", suggestRemit: "如何向海外汇款？", suggestSavings: "存款和储蓄有什么区别？",
      questionLabel: "输入问题", placeholder: "请询问韩国银行业务…", inputHint: "请勿输入个人信息", send: "发送",
      disclaimer: "AI 信息仅供参考。交易条件和办理资格请向金融机构确认。", assistant: "K-FinGuide", you: "我",
      sources: "引用的官方资料", noSources: "没有可显示的来源。", report: "举报回答", reportEyebrow: "帮助我们改进回答",
      reportTitle: "这个回答有问题吗？", reportLabel: "举报内容", reportPlaceholder: "请说明哪里不准确。", cancel: "取消",
      submitReport: "发送举报", summaryTitle: "去银行前请确认", summaryEmpty: "目前还没有可整理的回答。",
      statuses: { answered: "已核对来源", no_evidence: "资料不足", out_of_scope: "超出服务范围", needs_clarification: "请补充问题" },
      category: { account: "开户", savings: "储蓄", remittance: "海外汇款", other: "其他" },
      detected: "识别语言", confidence: "置信度", guideEmpty: "暂无此语言的指南。", loading: "正在查询官方资料",
      invalidQuestion: "请输入 1 到 1,000 个字符的问题。", requestFailed: "无法处理请求，请稍后重试。", reportSent: "已发送举报。",
      reportFailed: "无法发送举报。", historyFailed: "无法加载最近的对话。", sourceMeta: "收集日期", published: "发布日期", bank: "银行",
      guide: "指南", purpose: "咨询目的", documents: "需要准备的文件", questions: "提出的问题", copy: "复制", copied: "已复制回答。",
    },
    vi: {
      auto: "Tự động nhận diện", newChat: "Câu hỏi mới", guideLabel: "Hướng dẫn nhanh", arrivalGuide: "Tôi mới đến Hàn Quốc",
      accountUse: "Khi nào cần tài khoản ngân hàng?", remittance: "Tìm hiểu chuyển tiền", privacyTitle: "Bảo vệ thông tin",
      privacyText: "Thông tin nhạy cảm được che trước khi xử lý. Không nhập mật khẩu hoặc toàn bộ số tài khoản.",
      summaryCard: "Thẻ tóm tắt tư vấn", languageLabel: "Ngôn ngữ hiển thị", eyebrow: "Ngân hàng tại Hàn Quốc",
      welcomeTitle: "Cuộc sống tài chính ở Hàn Quốc,<br>hỏi đáp dễ dàng hơn.",
      welcomeDescription: "Hỏi về mở tài khoản, tiết kiệm hoặc chuyển tiền ra nước ngoài.",
      suggestAccount: "Cần giấy tờ gì để mở tài khoản?", suggestRemit: "Làm thế nào để chuyển tiền ra nước ngoài?",
      suggestSavings: "Tiết kiệm và tiền gửi khác nhau thế nào?", questionLabel: "Nhập câu hỏi",
      placeholder: "Hỏi về dịch vụ ngân hàng tại Hàn Quốc…", inputHint: "Không nhập thông tin cá nhân", send: "Gửi",
      disclaimer: "Thông tin AI chỉ để tham khảo. Vui lòng xác nhận điều kiện giao dịch với tổ chức tài chính.",
      assistant: "K-FinGuide", you: "Bạn", sources: "Nguồn chính thức được sử dụng", noSources: "Không có nguồn để hiển thị.",
      report: "Báo cáo câu trả lời", reportEyebrow: "Giúp chúng tôi cải thiện", reportTitle: "Câu trả lời này có vấn đề?",
      reportLabel: "Chi tiết báo cáo", reportPlaceholder: "Hãy cho biết nội dung chưa chính xác.", cancel: "Hủy",
      submitReport: "Gửi báo cáo", summaryTitle: "Thông tin cần biết trước khi đến ngân hàng",
      summaryEmpty: "Chưa có câu trả lời nào để tóm tắt.",
      statuses: { answered: "Đã kiểm tra nguồn", no_evidence: "Chưa đủ tài liệu", out_of_scope: "Ngoài phạm vi hỗ trợ", needs_clarification: "Vui lòng làm rõ" },
      category: { account: "Mở tài khoản", savings: "Tiết kiệm", remittance: "Chuyển tiền", other: "Khác" },
      detected: "Ngôn ngữ nhận diện", confidence: "Độ tin cậy", guideEmpty: "Chưa có hướng dẫn bằng ngôn ngữ này.",
      loading: "Đang kiểm tra tài liệu chính thức", invalidQuestion: "Nhập câu hỏi từ 1 đến 1.000 ký tự.",
      requestFailed: "Không thể xử lý yêu cầu. Vui lòng thử lại.", reportSent: "Đã gửi báo cáo.", reportFailed: "Không thể gửi báo cáo.",
      historyFailed: "Không thể tải cuộc trò chuyện gần đây.", sourceMeta: "Ngày thu thập", published: "Ngày đăng", bank: "Ngân hàng", guide: "Hướng dẫn",
      purpose: "Mục đích tư vấn", documents: "Giấy tờ cần chuẩn bị", questions: "Câu hỏi đã trao đổi", copy: "Sao chép", copied: "Đã sao chép câu trả lời.",
    },
    ru: {
      auto: "Автоопределение", newChat: "Новый вопрос", guideLabel: "Быстрые инструкции", arrivalGuide: "Я только приехал(а) в Корею",
      accountUse: "Когда нужен банковский счёт?", remittance: "О международном переводе", privacyTitle: "Защита данных",
      privacyText: "Конфиденциальные данные скрываются перед обработкой. Не вводите пароль или полный номер счёта.",
      summaryCard: "Карточка консультации", languageLabel: "Язык интерфейса", eyebrow: "Банки в Корее",
      welcomeTitle: "Финансы в Корее —<br>спрашивайте свободно.",
      welcomeDescription: "Спросите об открытии счёта, накоплениях или международном переводе.",
      suggestAccount: "Какие документы нужны для открытия счёта?", suggestRemit: "Как отправить деньги за границу?",
      suggestSavings: "Чем отличаются вклады и накопления?", questionLabel: "Введите вопрос",
      placeholder: "Задайте вопрос о банках в Корее…", inputHint: "Не указывайте личные данные", send: "Отправить",
      disclaimer: "Ответ ИИ носит справочный характер. Уточните условия и право на оформление в финансовой организации.",
      assistant: "K-FinGuide", you: "Вы", sources: "Использованные официальные источники", noSources: "Нет источников для отображения.",
      report: "Пожаловаться на ответ", reportEyebrow: "Помогите улучшить сервис", reportTitle: "В ответе есть ошибка?",
      reportLabel: "Подробности жалобы", reportPlaceholder: "Укажите, что кажется неверным.", cancel: "Отмена",
      submitReport: "Отправить жалобу", summaryTitle: "Что проверить перед визитом в банк",
      summaryEmpty: "Пока нет ответов для создания сводки.",
      statuses: { answered: "Источники проверены", no_evidence: "Недостаточно данных", out_of_scope: "Вне сферы поддержки", needs_clarification: "Уточните вопрос" },
      category: { account: "Открытие счёта", savings: "Накопления", remittance: "Перевод денег", other: "Другое" },
      detected: "Определённый язык", confidence: "Уверенность", guideEmpty: "На этом языке пока нет инструкции.",
      loading: "Проверяем официальные источники", invalidQuestion: "Введите вопрос длиной от 1 до 1 000 символов.",
      requestFailed: "Не удалось обработать запрос. Попробуйте ещё раз.", reportSent: "Жалоба отправлена.", reportFailed: "Не удалось отправить жалобу.",
      historyFailed: "Не удалось загрузить недавний разговор.", sourceMeta: "Дата сбора", published: "Дата публикации", bank: "Банк", guide: "Инструкция",
      purpose: "Цель консультации", documents: "Необходимые документы", questions: "Заданные вопросы", copy: "Копировать", copied: "Ответ скопирован.",
    },
  };

  const SUGGESTIONS = {
    ko: ["계좌를 만들 때 필요한 서류가 무엇인가요?", "해외로 송금하는 방법을 알려주세요.", "예금과 적금의 차이를 알려주세요."],
    en: ["What documents do I need to open a bank account?", "How can I send money overseas?", "What is the difference between savings and a time deposit?"],
    "zh-Hans": ["开银行账户需要什么文件？", "如何向海外汇款？", "储蓄和定期存款有什么区别？"],
    vi: ["Tôi cần giấy tờ gì để mở tài khoản ngân hàng?", "Làm thế nào để chuyển tiền ra nước ngoài?", "Tiền tiết kiệm và tiền gửi có gì khác nhau?"],
    ru: ["Какие документы нужны для открытия банковского счёта?", "Как перевести деньги за границу?", "Чем отличаются накопительный и срочный вклад?"],
  };  const GUIDE_SUMMARIES = {
    ko: {
      "arrival-guide": "입국 직후에는 계좌 개설에 필요한 신분증과 체류·거주 관련 서류를 먼저 확인하세요.",
      "account-use": "급여 수령, 월세·공과금 납부, 카드 결제나 송금이 필요할 때 계좌를 이용하면 편리합니다.",
      "remittance-comparison": "해외송금 전 수수료, 적용 환율, 수취 수수료와 도착 시간을 함께 비교하세요.",
    },
    en: {
      "arrival-guide": "After arriving, first check which identity and residence documents are needed to open an account.",
      "account-use": "An account is useful for receiving salary, paying rent or bills, using a debit card, and sending money.",
      "remittance-comparison": "Before sending money abroad, compare transfer fees, exchange rates, receiving fees, and delivery times.",
    },
    "zh-Hans": {
      "arrival-guide": "抵达韩国后，请先确认开户所需的身份证明、居留和住址材料。",
      "account-use": "收工资、支付房租和账单、刷卡或汇款时，银行账户会很方便。",
      "remittance-comparison": "汇款前请比较手续费、适用汇率、收款手续费和到账时间。",
    },
    vi: {
      "arrival-guide": "Sau khi đến Hàn Quốc, hãy kiểm tra giấy tờ tùy thân, cư trú và địa chỉ cần để mở tài khoản.",
      "account-use": "Tài khoản hữu ích để nhận lương, trả tiền thuê nhà hoặc hóa đơn, thanh toán thẻ và chuyển tiền.",
      "remittance-comparison": "Trước khi chuyển tiền quốc tế, hãy so sánh phí chuyển, tỷ giá, phí nhận và thời gian nhận tiền.",
    },
    ru: {
      "arrival-guide": "После приезда сначала уточните, какие документы, подтверждающие личность, статус пребывания и адрес, нужны для счёта.",
      "account-use": "Счёт удобен для получения зарплаты, оплаты аренды и счетов, покупок картой и переводов.",
      "remittance-comparison": "Перед переводом за границу сравните комиссию, курс, плату за получение и срок зачисления.",
    },
  };



  const el = (id) => document.getElementById(id);
  const ui = {
    language: el("language-select"), form: el("chat-form"), input: el("question-input"), send: el("send-button"),
    count: el("char-count"), welcome: el("welcome"), messages: el("message-list"), anchor: el("scroll-anchor"),
    toast: el("toast"), contentDialog: el("content-dialog"), contentTitle: el("content-title"),
    contentBody: el("content-body"), summaryDialog: el("summary-dialog"), summaryBody: el("summary-body"),
    reportDialog: el("report-dialog"), reportForm: el("report-form"), reportDetail: el("report-detail"),
  };
  let lastAnswerId = null;
  let toastTimer = null;
  let isSending = false;
  let backendLanguages = [];
  let conversationGeneration = 0;

  function languageCode() {
    return ui.language.value === "auto" ? "ko" : (TEXT[ui.language.value] ? ui.language.value : "en");
  }

  function tr(key) {
    const dictionary = TEXT[languageCode()] || TEXT.ko;
    return dictionary[key] ?? TEXT.ko[key] ?? key;
  }

  function applyLanguage() {
    const code = languageCode();
    const dictionary = TEXT[code] || TEXT.ko;
    document.documentElement.lang = code === "zh-Hans" ? "zh-CN" : code;
    document.querySelectorAll("[data-i18n]").forEach((node) => {
      const key = node.dataset.i18n;
      if (dictionary[key] !== undefined) node.innerHTML = dictionary[key];
    });
    document.querySelectorAll("[data-i18n-placeholder]").forEach((node) => {
      const key = node.dataset.i18nPlaceholder;
      if (dictionary[key] !== undefined) node.placeholder = dictionary[key];
    });
    ui.input.placeholder = dictionary.placeholder;
    ui.language.setAttribute("aria-label", dictionary.languageLabel);
    ui.send.setAttribute("aria-label", dictionary.send);
    const autoOption = ui.language.querySelector('option[value="auto"]');
    if (autoOption) autoOption.textContent = dictionary.auto;
    document.querySelectorAll(".suggestion").forEach((button, index) => {
      button.dataset.question = (SUGGESTIONS[code] || SUGGESTIONS.en)[index];
    });    document.querySelectorAll("[data-guide-summary]").forEach((node) => {
      node.textContent = GUIDE_SUMMARIES[code]?.[node.dataset.guideSummary]
        || GUIDE_SUMMARIES.en[node.dataset.guideSummary];
    });

    ui.count.textContent = `${ui.input.value.length} / 1000`;
  }

  function showToast(message) {
    ui.toast.textContent = message;
    ui.toast.classList.add("visible");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => ui.toast.classList.remove("visible"), 3200);
  }

  async function api(path, options = {}) {
    const response = await fetch(path, {
      credentials: "same-origin",
      ...options,
      headers: { ...(options.body ? { "Content-Type": "application/json" } : {}), ...(options.headers || {}) },
    });
    let data = {};
    try { data = await response.json(); } catch (_) { /* A non-JSON response is reported below. */ }
    if (!response.ok) {
      const error = new Error(data?.error?.message || tr("requestFailed"));
      error.status = response.status;
      error.code = data?.error?.code;
      throw error;
    }
    return data;
  }

  function safeExternalUrl(value) {
    try {
      const parsed = new URL(value, window.location.origin);
      return parsed.protocol === "https:" ? parsed.href : null;
    } catch (_) { return null; }
  }

  function appendUserMessage(question) {
    const article = document.createElement("article");
    article.className = "message user";
    const content = document.createElement("div");
    content.className = "message-content";
    const meta = document.createElement("div");
    meta.className = "message-meta";
    const name = document.createElement("strong");
    name.textContent = tr("you");
    meta.append(name);
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = question;
    content.append(meta, bubble);
    article.append(content);
    ui.messages.append(article);
    ui.welcome.hidden = true;
    scrollToLatest();
  }

  function appendLoadingMessage() {
    const article = document.createElement("article");
    article.className = "message assistant loading-message";
    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = "K";
    avatar.setAttribute("aria-hidden", "true");
    const content = document.createElement("div");
    content.className = "message-content";
    const meta = document.createElement("div");
    meta.className = "message-meta";
    const name = document.createElement("strong");
    name.textContent = "K-FinGuide";
    meta.append(name);
    const bubble = document.createElement("div");
    bubble.className = "bubble typing";
    bubble.textContent = tr("loading");
    content.append(meta, bubble);
    article.append(avatar, content);
    ui.messages.append(article);
    scrollToLatest();
    return article;
  }

  function addSources(parent, sources = []) {
    const details = document.createElement("details");
    details.className = "source-details";
    const summary = document.createElement("summary");
    summary.textContent = `${tr("sources")} · ${sources.length}`;
    details.append(summary);
    const list = document.createElement("div");
    list.className = "source-list";
    if (!sources.length) {
      const empty = document.createElement("p");
      empty.className = "empty-note";
      empty.textContent = tr("noSources");
      list.append(empty);
    }
    sources.forEach((source) => {
      const card = document.createElement("div");
      card.className = "source-card";
      const link = document.createElement("a");
      const href = safeExternalUrl(source.url || source.source_url);
      link.textContent = source.title || source.source_name || source.document_id || source.source_id || "Official source";
      if (href) {
        link.href = href;
        link.target = "_blank";
        link.rel = "noopener noreferrer";
      } else {
        link.removeAttribute("href");
        link.setAttribute("aria-disabled", "true");
      }
      card.append(link);
      const meta = document.createElement("p");
      const fields = [];
      if (source.bank) fields.push(`${tr("bank")}: ${source.bank}`);
      if (source.collected_at || source.collected_date) fields.push(`${tr("sourceMeta")}: ${source.collected_at || source.collected_date}`);
      if (source.published) fields.push(`${tr("published")}: ${source.published}`);
      if (source.page) fields.push(`p. ${source.page}`);
      meta.textContent = fields.join(" · ");
      if (meta.textContent) card.append(meta);
      list.append(card);
    });
    details.append(list);
    parent.append(details);
  }

  function renderAssistant(response, { history = false } = {}) {
    const article = document.createElement("article");
    article.className = "message assistant";
    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = "K";
    avatar.setAttribute("aria-hidden", "true");
    const content = document.createElement("div");
    content.className = "message-content";
    const meta = document.createElement("div");
    meta.className = "message-meta";
    const name = document.createElement("strong");
    name.textContent = tr("assistant");
    meta.append(name);
    // The dev-branch generator uses `ok`/`no_source`; the Flask API branch
    // uses `answered`/`no_evidence`. Render both without changing API data.
    const status = ({ ok: "answered", no_source: "no_evidence" })[response.status] || response.status;
    if (status && TEXT[languageCode()]?.statuses?.[status]) {
      const pill = document.createElement("span");
      pill.className = `status-pill ${status}`;
      pill.textContent = TEXT[languageCode()].statuses[status];
      meta.append(pill);
    }
    if (response.language) {
      const detected = document.createElement("span");
      const language = LANGUAGES.find((item) => item.code === response.language);
      detected.textContent = language ? `${language.flag} ${language.native}` : response.language;
      meta.append(detected);
    }
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = response.answer || response.error?.message || tr("requestFailed");
    content.append(meta, bubble);
    if (Array.isArray(response.sources) && response.sources.length) addSources(content, response.sources);

    const extras = document.createElement("div");
    extras.className = "answer-extra";
    const prediction = Array.isArray(response.classification) && response.classification[0];
    if (prediction) {
      const confidence = Number(prediction.confidence);
      const label = TEXT[languageCode()]?.category?.[prediction.label] || prediction.label;
      if (Number.isFinite(confidence)) {
        const badge = document.createElement("span");
        badge.className = "classification";
        badge.textContent = `${label} · ${tr("confidence")} ${Math.round(confidence * 100)}%`;
        extras.append(badge);
      }
    }
    if (response.id && !history && response.status) {
      const report = document.createElement("button");
      report.className = "report-button";
      report.type = "button";
      report.textContent = `⚑ ${tr("report")}`;
      report.addEventListener("click", () => {
        lastAnswerId = response.id;
        ui.reportDetail.value = "";
        ui.reportDialog.showModal();
      });
      extras.append(report);
    }
    if (extras.childElementCount) content.append(extras);
    if (response.disclaimer) {
      const note = document.createElement("p");
      note.className = "summary-note";
      note.style.marginTop = "8px";
      note.textContent = response.disclaimer;
      content.append(note);
    }
    article.append(avatar, content);
    ui.messages.append(article);
    if (response.id) lastAnswerId = response.id;
    ui.welcome.hidden = true;
    scrollToLatest();
  }

  function renderTurn(turn) {
    if (turn.question) appendUserMessage(turn.question);
    renderAssistant(turn, { history: true });
  }

  function scrollToLatest() {
    requestAnimationFrame(() => ui.anchor.scrollIntoView({ behavior: "smooth", block: "end" }));
  }

  function setBusy(busy) {
    isSending = busy;
    ui.send.disabled = busy;
    ui.input.disabled = busy;
    ui.send.querySelector("[data-i18n='send']").textContent = busy ? "…" : tr("send");
  }

  async function sendQuestion(question = ui.input.value) {
    const clean = question.trim();
    if (!clean || clean.length > 1000) {
      showToast(tr("invalidQuestion"));
      ui.input.focus();
      return;
    }
    if (isSending) return;
    const generation = conversationGeneration;
    appendUserMessage(clean);
    ui.input.value = "";
    ui.count.textContent = "0 / 1000";
    ui.input.style.height = "auto";
    setBusy(true);
    const loading = appendLoadingMessage();
    const payload = { question: clean, version: "A" };
    // Keep the five agreed UI choices available while older server modes catch up.
    // If a selected language is not yet accepted by this server, let Translator
    // detect the language from the user's actual question instead of sending a
    // language code that the API will reject.
    if (ui.language.value !== "auto" && backendLanguages.includes(ui.language.value)) {
      payload.language = ui.language.value;
    }
    try {
      const response = await api("/api/chat", { method: "POST", body: JSON.stringify(payload) });
      loading.remove();
      if (generation !== conversationGeneration) return;
      renderAssistant(response);
    } catch (error) {
      loading.remove();
      if (generation !== conversationGeneration) return;
      renderAssistant({ answer: error.message || tr("requestFailed"), status: "error" });
    } finally {
      if (generation === conversationGeneration) {
        setBusy(false);
        ui.input.focus();
      }
    }
  }

  async function loadLanguages() {
    let serverLanguages = [];
    try {
      const data = await api("/api/languages");
      if (Array.isArray(data.languages)) serverLanguages = data.languages;
    } catch (_) {
      // The agreed five-language list remains available if the API is offline.
    }
    backendLanguages = serverLanguages;
    // The agreed language set is authoritative. Older backend revisions may return
    // a shorter list; keep the UI stable while those endpoints are being aligned.
    const expected = LANGUAGES.map((item) => item.code);
    const supported = expected.every((code) => serverLanguages.includes(code)) ? serverLanguages : expected;
    ui.language.replaceChildren();
    const auto = document.createElement("option");
    auto.value = "auto";
    auto.textContent = TEXT["ko"].auto;
    ui.language.append(auto);
    supported.forEach((code) => {
      const language = LANGUAGES.find((item) => item.code === code);
      if (!language) return;
      const option = document.createElement("option");
      option.value = language.code;
      option.textContent = `${language.flag} ${language.native}`;
      ui.language.append(option);
    });
    applyLanguage();
  }

  async function loadHistory() {
    const generation = conversationGeneration;
    try {
      const data = await api("/api/history");
      if (generation !== conversationGeneration) return;
      (Array.isArray(data.turns) ? data.turns : []).forEach(renderTurn);
      if (ui.messages.childElementCount) ui.welcome.hidden = true;
    } catch (_) {
      showToast(tr("historyFailed"));
    }
  }

  function arrayItems(value) {
    if (!Array.isArray(value)) return [];
    return value.map((item) => typeof item === "string" ? { text: item } : item).filter((item) => item && typeof item === "object");
  }

  async function openGuide(kind) {
    const language = ui.language.value === "auto" ? "ko" : ui.language.value;
    ui.contentTitle.textContent = `${tr("guide")} · ${TEXT[languageCode()][kind === "arrival-guide" ? "arrivalGuide" : kind === "account-use" ? "accountUse" : "remittance"] || kind}`;
    ui.contentBody.replaceChildren();    const summary = document.createElement("p");
    summary.className = "guide-summary-text";
    summary.textContent = GUIDE_SUMMARIES[languageCode()]?.[kind] || GUIDE_SUMMARIES.en[kind];
    ui.contentBody.append(summary);
    ui.contentDialog.showModal();
    return;

    const loading = document.createElement("p");
    loading.className = "empty-note";
    loading.textContent = tr("loading");
    ui.contentBody.append(loading);
    ui.contentDialog.showModal();
    try {
      const data = await api(`/api/content/${encodeURIComponent(kind)}?language=${encodeURIComponent(language)}`);
      ui.contentBody.replaceChildren();
      const items = arrayItems(data.items);
      if (!items.length) {
        const empty = document.createElement("p");
        empty.className = "empty-note";
        empty.textContent = tr("guideEmpty");
        ui.contentBody.append(empty);
        return;
      }
      items.forEach((item, index) => {
        const card = document.createElement("article");
        card.className = "content-item";
        const heading = document.createElement("h3");
        heading.textContent = item.title || item.name || `${tr("guide")} ${index + 1}`;
        const body = document.createElement("p");
        body.textContent = item.content || item.description || item.text || "";
        card.append(heading, body);
        const url = safeExternalUrl(item.url);
        if (url) {
          const source = document.createElement("a");
          source.href = url;
          source.target = "_blank";
          source.rel = "noopener noreferrer";
          source.textContent = item.collected_at ? `${item.url} · ${tr("sourceMeta")}: ${item.collected_at}` : item.url;
          card.append(source);
        }
        ui.contentBody.append(card);
      });
    } catch (error) {
      ui.contentBody.replaceChildren();
      const message = document.createElement("p");
      message.className = "empty-note";
      message.textContent = error.message || tr("guideEmpty");
      ui.contentBody.append(message);
    }
  }

  function renderSummarySection(container, language, card) {
    const dictionary = TEXT[language] || TEXT.en;
    const fields = [
      [dictionary.purpose, card?.purpose],
      [dictionary.documents, card?.documents],
      [dictionary.questions, card?.questions],
    ];
    fields.forEach(([title, values]) => {
      if (!Array.isArray(values) || values.length === 0) return;
      const section = document.createElement("section");
      section.className = "summary-section";
      const heading = document.createElement("h3");
      heading.textContent = title;
      const list = document.createElement("ul");
      values.forEach((value) => {
        const li = document.createElement("li");
        li.textContent = String(value);
        list.append(li);
      });
      section.append(heading, list);
      container.append(section);
    });
  }

  async function openSummary() {
    ui.summaryBody.replaceChildren();
    const loading = document.createElement("p");
    loading.className = "empty-note";
    loading.textContent = tr("loading");
    ui.summaryBody.append(loading);
    ui.summaryDialog.showModal();
    try {
      const data = await api("/api/summary-card", { method: "POST", body: JSON.stringify({}) });
      ui.summaryBody.replaceChildren();
      const codes = ["ko", data.language].filter((code, index, all) => code && all.indexOf(code) === index && data[code]);
      codes.forEach((code) => renderSummarySection(ui.summaryBody, code, data[code]));
      if (!ui.summaryBody.childElementCount) {
        const empty = document.createElement("p");
        empty.className = "empty-note";
        empty.textContent = tr("summaryEmpty");
        ui.summaryBody.append(empty);
      }
    } catch (error) {
      ui.summaryBody.replaceChildren();
      const message = document.createElement("p");
      message.className = "empty-note";
      message.textContent = error.message || tr("summaryEmpty");
      ui.summaryBody.append(message);
    }
  }

  async function submitReport(event) {
    event.preventDefault();
    const detail = ui.reportDetail.value.trim();
    if (!lastAnswerId || !detail) return;
    const submit = ui.reportForm.querySelector("button[type='submit']");
    submit.disabled = true;
    try {
      await api("/api/reports", { method: "POST", body: JSON.stringify({ answer_id: lastAnswerId, detail }) });
      ui.reportDialog.close();
      showToast(tr("reportSent"));
    } catch (error) {
      showToast(error.message || tr("reportFailed"));
    } finally {
      submit.disabled = false;
    }
  }

  function startNewChat() {
    conversationGeneration += 1;
    ui.messages.replaceChildren();
    ui.welcome.hidden = false;
    ui.input.value = "";
    ui.input.style.height = "auto";
    ui.count.textContent = "0 / 1000";
    ui.reportDetail.value = "";
    ui.summaryBody.replaceChildren();
    lastAnswerId = null;
    setBusy(false);
    [ui.contentDialog, ui.summaryDialog, ui.reportDialog].forEach((dialog) => {
      if (dialog.open) dialog.close();
    });
    document.querySelector(".conversation").scrollTo({ top: 0, behavior: "smooth" });
    ui.input.focus();
    return;

    ui.input.value = "";
    ui.count.textContent = "0 / 1000";
    ui.input.focus();
    document.querySelector(".composer-area").scrollIntoView({ behavior: "smooth", block: "end" });
  }

  ui.language.addEventListener("change", applyLanguage);
  ui.input.addEventListener("input", () => {
    ui.count.textContent = `${ui.input.value.length} / 1000`;
    ui.input.style.height = "auto";
    ui.input.style.height = `${Math.min(ui.input.scrollHeight, 160)}px`;
  });
  ui.input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      ui.form.requestSubmit();
    }
  });
  ui.form.addEventListener("submit", (event) => {
    event.preventDefault();
    sendQuestion();
  });
  document.querySelectorAll(".suggestion").forEach((button) => button.addEventListener("click", () => sendQuestion(button.dataset.question)));
  document.querySelectorAll("[data-guide]").forEach((button) => button.addEventListener("click", () => openGuide(button.dataset.guide)));
  document.querySelectorAll("[data-close]").forEach((button) => button.addEventListener("click", () => el(button.dataset.close).close()));
  el("new-chat").addEventListener("click", startNewChat);
  el("summary-button").addEventListener("click", openSummary);
  ui.reportForm.addEventListener("submit", submitReport);

  applyLanguage();
  Promise.all([loadLanguages(), loadHistory()]);
})();
