# Study NHCH

## Tự động thêm môn từ file nguồn

Đặt file nguồn trực tiếp trong `subjects/<slug-môn>/` hoặc trong `subjects/<slug-môn>/sources/`.

Ví dụ:

```text
subjects/
├── nls/
│   └── OnTap.pdf
└── ly/
    └── NHCH.pdf
```

Mỗi folder môn chỉ xuất hiện trên website khi có ít nhất một file nguồn hỗ trợ (`pdf`, `docx`, `txt`, `md`, `json`, `csv`).

## Đáp án chưa xác minh

Nếu nguồn không chứa đáp án, câu được đánh dấu đỏ `UNVERIFIED` trên website. Sau mỗi lần build, danh sách chi tiết nằm ở:

```text
assets/unverified-report.json
```

Để nhập đáp án thủ công, sửa:

```text
answers/manual-answers.json
```

Sau khi commit/push, GitHub Actions tự build lại. Đáp án thủ công được ghi `MANUAL`, không được coi là `VERIFIED`.
