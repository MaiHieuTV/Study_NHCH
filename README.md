# StudyHub — AMOLED Edition

## Cách thêm môn

Tạo:

```text
subjects/
└── vat-ly/
    └── sources/
        ├── NHCH.docx
        └── giao-trinh.pdf
```

- NHCH = ngân hàng câu hỏi, PDF/DOCX/TXT/MD.
- Giáo trình là **tùy chọn**; có thể dùng làm nguồn tham chiếu.
- Không cần sửa `index.html`.
- Push lên GitHub. Workflow sẽ parse và tạo `subjects/vat-ly/generated/questions.json`.

## Phân loại

Schema hỗ trợ:
- môn
- chương/bài
- loại câu: lý thuyết, tính toán, từ vựng...
- mức 1/2/3/4
- answer
- verification.status
- confidence
- sources

## Đáp án

Không coi Google hay kết quả tìm kiếm đầu tiên là đáp án chuẩn. Parser không tự bịa đáp án. Để tự động xác minh Internet cần tích hợp một search provider/API và quy tắc evidence; giáo trình/đáp án chính thức được ưu tiên.

## GitHub Pages

Bật Pages bằng GitHub Actions. `index.html` là frontend tĩnh, không cần server để chạy giao diện.
