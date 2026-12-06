"""Backend language codes and static API error translations (no external calls)."""

SUPPORTED_LANGUAGES = ("ko", "en", "zh-Hans", "vi", "ru")

# The Korean message is the existing fallback and also distinguishes errors
# sharing a public error code, such as invalid_question and content_unavailable.
_ERROR_TRANSLATIONS = {
    "요청을 처리할 수 없습니다.": {
        "en": "The request could not be processed.",
        "zh-Hans": "无法处理此请求。",
        "vi": "Không thể xử lý yêu cầu.",
        "ru": "Не удалось обработать запрос.",
    },
    "서비스 연결이 지연되고 있습니다. 잠시 후 다시 시도해 주세요.": {
        "en": "The service is temporarily unavailable. Please try again shortly.",
        "zh-Hans": "服务暂时不可用，请稍后重试。",
        "vi": "Dịch vụ tạm thời không khả dụng. Vui lòng thử lại sau ít phút.",
        "ru": "Сервис временно недоступен. Повторите попытку немного позже.",
    },
    "JSON 객체를 입력해 주세요.": {
        "en": "Please provide a JSON object.",
        "zh-Hans": "请提供 JSON 对象。",
        "vi": "Vui lòng gửi một đối tượng JSON.",
        "ru": "Передайте объект JSON.",
    },
    "질문은 1~1000자로 입력해 주세요.": {
        "en": "Please enter a question of 1 to 1,000 characters.",
        "zh-Hans": "请输入 1 至 1000 个字符的问题。",
        "vi": "Vui lòng nhập câu hỏi từ 1 đến 1.000 ký tự.",
        "ru": "Введите вопрос длиной от 1 до 1000 символов.",
    },
    "지원하는 언어 코드를 입력해 주세요.": {
        "en": "Please provide a supported language code.",
        "zh-Hans": "请输入支持的语言代码。",
        "vi": "Vui lòng nhập mã ngôn ngữ được hỗ trợ.",
        "ru": "Укажите код поддерживаемого языка.",
    },
    "버전은 A 또는 B를 입력해 주세요.": {
        "en": "Please select version A or B.",
        "zh-Hans": "请选择版本 A 或 B。",
        "vi": "Vui lòng chọn phiên bản A hoặc B.",
        "ru": "Выберите версию A или B.",
    },
    "버전 B 분류기가 연결되지 않았습니다.": {
        "en": "The classifier for version B is not connected.",
        "zh-Hans": "版本 B 的分类器尚未连接。",
        "vi": "Bộ phân loại của phiên bản B chưa được kết nối.",
        "ru": "Классификатор версии B не подключён.",
    },
    "개인정보를 제외한 질문을 입력해 주세요.": {
        "en": "Please enter a question without personal information.",
        "zh-Hans": "请输入不含个人信息的问题。",
        "vi": "Vui lòng nhập câu hỏi không chứa thông tin cá nhân.",
        "ru": "Введите вопрос без персональных данных.",
    },
    "근거가 확인된 답변을 받은 뒤 요약 카드를 만들 수 있습니다.": {
        "en": "You can create a summary card after receiving an answer supported by sources.",
        "zh-Hans": "获得有来源依据的回答后，即可创建摘要卡片。",
        "vi": "Bạn có thể tạo thẻ tóm tắt sau khi nhận được câu trả lời có nguồn xác thực.",
        "ru": "Карточку можно создать после получения ответа, подтверждённого источниками.",
    },
    "답변 ID와 신고 내용을 입력해 주세요.": {
        "en": "Please provide the answer ID and report details.",
        "zh-Hans": "请提供回答 ID 和举报内容。",
        "vi": "Vui lòng cung cấp ID câu trả lời và nội dung báo cáo.",
        "ru": "Укажите ID ответа и содержание жалобы.",
    },
    "현재 대화에서 답변을 찾지 못했습니다.": {
        "en": "The answer was not found in the current conversation.",
        "zh-Hans": "在当前对话中找不到该回答。",
        "vi": "Không tìm thấy câu trả lời trong cuộc hội thoại hiện tại.",
        "ru": "Ответ не найден в текущем разговоре.",
    },
    "관리자 인증이 필요합니다.": {
        "en": "Administrator authentication is required.",
        "zh-Hans": "需要管理员身份验证。",
        "vi": "Cần xác thực quản trị viên.",
        "ru": "Требуется авторизация администратора.",
    },
    "신고 처리 상태를 확인해 주세요.": {
        "en": "Please check the report status.",
        "zh-Hans": "请检查举报处理状态。",
        "vi": "Vui lòng kiểm tra trạng thái xử lý báo cáo.",
        "ru": "Проверьте статус обработки жалобы.",
    },
    "신고를 찾지 못했습니다.": {
        "en": "The report was not found.",
        "zh-Hans": "找不到该举报。",
        "vi": "Không tìm thấy báo cáo.",
        "ru": "Жалоба не найдена.",
    },
    "안내 자료를 찾지 못했습니다.": {
        "en": "The guide was not found.",
        "zh-Hans": "找不到该指南。",
        "vi": "Không tìm thấy tài liệu hướng dẫn.",
        "ru": "Справочные материалы не найдены.",
    },
    "언어 코드를 확인해 주세요.": {
        "en": "Please check the language code.",
        "zh-Hans": "请检查语言代码。",
        "vi": "Vui lòng kiểm tra mã ngôn ngữ.",
        "ru": "Проверьте код языка.",
    },
    "등록된 안내 자료가 없습니다.": {
        "en": "No guide content is available.",
        "zh-Hans": "暂无已登记的指南内容。",
        "vi": "Chưa có tài liệu hướng dẫn được đăng ký.",
        "ru": "Справочные материалы пока не добавлены.",
    },
    "안내 자료를 불러오지 못했습니다.": {
        "en": "The guide content could not be loaded.",
        "zh-Hans": "无法加载指南内容。",
        "vi": "Không thể tải tài liệu hướng dẫn.",
        "ru": "Не удалось загрузить справочные материалы.",
    },
}


def localize_error(message, language):
    """Use a valid explicit selection; keep existing text for missing/invalid codes."""
    if not isinstance(language, str) or language not in SUPPORTED_LANGUAGES:
        return message
    return _ERROR_TRANSLATIONS.get(message, {}).get(language, message)
