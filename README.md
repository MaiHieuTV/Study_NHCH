# StudyHub NHCH

Hệ thống ôn tập câu hỏi trắc nghiệm đa môn, chạy hoàn toàn trên GitHub Pages.

## Cấu trúc thư mục

```
├── index.html                    ← App chính (không sửa)
├── assets/
│   └── generated-data.json       ← Tự động tạo bởi GitHub Actions (không sửa tay)
├── answers/
│   ├── manual-answers.json       ← Đáp án nhập tay (xem bên dưới)
│   └── online-answers.json       ← Tự động tìm bởi Actions
├── subjects/
│   └── <slug-mon-hoc>/
│       ├── subject.json          ← Tên/mã môn (tùy chọn)
│       └── sources/
│           ├── de-cuong.pdf
│           └── ngan-hang.docx
└── tools/                        ← Script Python (không sửa)
```

## Thêm môn học mới

1. Tạo thư mục trong `subjects/` với tên slug (không dấu, dùng `-`):
   ```
   subjects/triet-hoc/
   subjects/vat-ly/
   subjects/tieng-anh/
   ```

2. Thêm file nguồn vào `subjects/<môn>/sources/`:
   - Hỗ trợ: `.pdf`, `.docx`, `.txt`, `.md`, `.json`, `.csv`
   - File phải có câu hỏi dạng: `Câu 1. ...` và đáp án `A. ... B. ... C. ... D. ...`

3. Tùy chọn tạo `subjects/<môn>/subject.json`:
   ```json
   { "name": "Triết học Mác-Lênin", "code": "TRIẾT", "icon": "T" }
   ```

4. Push lên GitHub → Actions tự động build trong ~2 phút.

## Nhập đáp án thủ công

**Cách 1 — Qua giao diện web:**
- Vào tab **Quản trị** → đăng nhập `TV` / `VTV`
- Chọn đáp án từng câu → nhấn **Xuất manual-answers.json**
- Thay thế file `answers/manual-answers.json` trên repo → push

**Cách 2 — Chỉnh tay file JSON:**
```json
{
  "answers": {
    "TenFile-1": "a",
    "TenFile-2": "c"
  }
}
```
Giá trị là `"a"`, `"b"`, `"c"`, `"d"` (chữ thường).

## Deploy GitHub Pages

Settings → Pages → Source: **Deploy from branch** → `main` / `/ (root)`

URL: `https://<username>.github.io/<repo-name>/`
