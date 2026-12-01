# Thêm môn học mới

Tạo thư mục con trong `subjects/` với tên slug (không dấu, dùng dấu gạch ngang):

```
subjects/
└── ten-mon-hoc/
    ├── subject.json          ← tên, mã môn, icon (tùy chọn)
    └── sources/
        ├── de-cuong.pdf
        └── ngan-hang-cau.docx
```

**subject.json** (tùy chọn):
```json
{
  "name": "Tên đầy đủ môn học",
  "code": "MÃ",
  "icon": "X"
}
```

Sau khi push lên GitHub, Actions sẽ tự động parse và build lại `assets/generated-data.json`.
