# Nhập đáp án thủ công

Khi website báo đỏ `UNVERIFIED`, mở `assets/unverified-report.json` để lấy `id` của câu chưa có đáp án.

Thêm vào `answers/manual-answers.json`:

```json
{
  "answers": {
    "OnTap_200cau_HK1_26-27_V4.1-1": "a",
    "OnTap_200cau_HK1_26-27_V4.1-2": "c"
  }
}
```

Chỉ dùng `a` đến `h`. Sau đó commit/push. GitHub Actions sẽ build lại tự động.

Đáp án nhập thủ công được gắn trạng thái `MANUAL`, không giả mạo thành `VERIFIED`.
